from rest_framework import viewsets, status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from django.db import transaction
from .models import Meeting, MeetingOutboxEvent
from .serializers import MeetingSerializer


def _outbox_payload_with_saga_meta(request, payload):
    if not isinstance(payload, dict):
        return payload

    enriched_payload = dict(payload)
    saga_id = request.headers.get('X-Saga-Id') or request.META.get('HTTP_X_SAGA_ID')
    correlation_id = request.headers.get('X-Correlation-Id') or request.META.get('HTTP_X_CORRELATION_ID')
    idempotency_key = request.headers.get('Idempotency-Key') or request.META.get('HTTP_IDEMPOTENCY_KEY')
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
