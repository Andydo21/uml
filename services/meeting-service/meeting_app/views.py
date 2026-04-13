from rest_framework import viewsets, status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
import json
import hashlib
from django.db import transaction
from .models import Meeting, MeetingOutboxEvent, MeetingIdempotencyRecord
from .serializers import MeetingSerializer


def _request_hash(request):
    payload = request.data if hasattr(request, 'data') else {}
    raw_payload = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(f'{request.path}:{raw_payload}'.encode('utf-8')).hexdigest()

def _get_idempotency_key(request):
    return request.headers.get('Idempotency-Key') or request.META.get('HTTP_IDEMPOTENCY_KEY')

def _get_replayed_response(request):
    idempotency_key = _get_idempotency_key(request)
    if not idempotency_key:
        return None

    request_signature = _request_hash(request)
    record = MeetingIdempotencyRecord.objects.filter(key=idempotency_key).first()
    if not record:
        return None

    if record.request_hash != request_signature:
        return Response(
            {'error': 'Idempotency key already used with different payload'},
            status=status.HTTP_409_CONFLICT,
        )

    return Response(record.response_body, status=record.response_status)

def _store_idempotent_response(request, response):
    idempotency_key = _get_idempotency_key(request)
    if not idempotency_key:
        return

    payload = response.data if isinstance(response.data, (dict, list)) else {'detail': str(response.data)}
    MeetingIdempotencyRecord.objects.update_or_create(
        key=idempotency_key,
        defaults={
            'endpoint': request.path,
            'request_hash': _request_hash(request),
            'response_status': int(response.status_code),
            'response_body': payload,
        },
    )

def _outbox_payload_with_saga_meta(request, payload):
    if not isinstance(payload, dict):
        return payload

    enriched_payload = dict(payload)
    saga_id = request.headers.get('X-Saga-Id') or request.META.get('HTTP_X_SAGA_ID')
    correlation_id = request.headers.get('X-Correlation-Id') or request.META.get('HTTP_X_CORRELATION_ID')
    idempotency_key = _get_idempotency_key(request)
    if saga_id:
        enriched_payload['_saga_id'] = saga_id
    if correlation_id:
        enriched_payload['_correlation_id'] = correlation_id
    if idempotency_key:
        enriched_payload['_idempotency_key'] = idempotency_key
    return enriched_payload

class MeetingViewSet(viewsets.ModelViewSet):
    """Orchestration for pitch sessions (Zoom/Meet)"""
    queryset = Meeting.objects.all()
    serializer_class = MeetingSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        replayed = _get_replayed_response(request)
        if replayed: return replayed
        response = super().create(request, *args, **kwargs)
        _store_idempotent_response(request, response)
        return response

    def update(self, request, *args, **kwargs):
        replayed = _get_replayed_response(request)
        if replayed: return replayed
        response = super().update(request, *args, **kwargs)
        _store_idempotent_response(request, response)
        return response

    def destroy(self, request, *args, **kwargs):
        replayed = _get_replayed_response(request)
        if replayed: return replayed
        response = super().destroy(request, *args, **kwargs)
        _store_idempotent_response(request, response)
        return response

    def perform_create(self, serializer):
        with transaction.atomic():
            meeting = serializer.save()
            MeetingOutboxEvent.objects.create(
                event_type='meeting_created',
                payload=_outbox_payload_with_saga_meta(self.request, MeetingSerializer(meeting).data),
            )

    def perform_update(self, serializer):
        with transaction.atomic():
            meeting = serializer.save()
            MeetingOutboxEvent.objects.create(
                event_type='meeting_updated',
                payload=_outbox_payload_with_saga_meta(self.request, MeetingSerializer(meeting).data),
            )

    def perform_destroy(self, instance):
        with transaction.atomic():
            meeting_id = instance.id
            MeetingOutboxEvent.objects.create(
                event_type='meeting_deleted',
                payload=_outbox_payload_with_saga_meta(self.request, {'id': meeting_id}),
            )
            instance.delete()

@api_view(['GET'])
def health_check(request):
    return Response({'status': 'healthy', 'service': 'meeting-service'})
