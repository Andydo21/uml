from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from django.db import transaction
import hashlib
import json
from .models import (
    PitchRequest,
    PitchBooking,
    Waitlist,
    PitchBookingHistory,
    BookingOutboxEvent,
    BookingIdempotencyRecord,
)
from .serializers import (
    PitchRequestSerializer, PitchBookingSerializer, 
    CreateBookingSerializer, WaitlistSerializer, 
    PitchBookingHistorySerializer
)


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
    record = BookingIdempotencyRecord.objects.filter(key=idempotency_key).first()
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
    BookingIdempotencyRecord.objects.update_or_create(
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

class PitchRequestViewSet(viewsets.ModelViewSet):
    """Startup applications for pitching"""
    queryset = PitchRequest.objects.all()
    serializer_class = PitchRequestSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        queryset = PitchRequest.objects.all()
        startup_id = self.request.query_params.get('startup_id')
        if startup_id:
            queryset = queryset.filter(startup_id=startup_id)
        return queryset

    def create(self, request, *args, **kwargs):
        replayed = _get_replayed_response(request)
        if replayed:
            return replayed

        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            with transaction.atomic():
                pitch_request = serializer.save()
                payload = _outbox_payload_with_saga_meta(request, PitchRequestSerializer(pitch_request).data)
                BookingOutboxEvent.objects.create(
                    event_type='pitch_request_created',
                    payload=payload,
                )
            response = Response(PitchRequestSerializer(pitch_request).data, status=status.HTTP_201_CREATED)
            _store_idempotent_response(request, response)
            return response

        response = Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        _store_idempotent_response(request, response)
        return response

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """Approve a pitch request"""
        replayed = _get_replayed_response(request)
        if replayed:
            return replayed

        pitch_request = self.get_object()
        with transaction.atomic():
            pitch_request.status = 'APPROVED'
            pitch_request.save()
            BookingOutboxEvent.objects.create(
                event_type='pitch_request_approved',
                payload=_outbox_payload_with_saga_meta(request, PitchRequestSerializer(pitch_request).data),
            )
        response = Response({'success': True, 'status': 'APPROVED'})
        _store_idempotent_response(request, response)
        return response

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Reject a pitch request"""
        replayed = _get_replayed_response(request)
        if replayed:
            return replayed

        pitch_request = self.get_object()
        with transaction.atomic():
            pitch_request.status = 'REJECTED'
            pitch_request.save()
            BookingOutboxEvent.objects.create(
                event_type='pitch_request_rejected',
                payload=_outbox_payload_with_saga_meta(request, PitchRequestSerializer(pitch_request).data),
            )
        response = Response({'success': True, 'status': 'REJECTED'})
        _store_idempotent_response(request, response)
        return response

class PitchBookingViewSet(viewsets.ModelViewSet):
    """Orchestration for pitch bookings"""
    queryset = PitchBooking.objects.all()
    serializer_class = PitchBookingSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        replayed = _get_replayed_response(request)
        if replayed:
            return replayed

        serializer = CreateBookingSerializer(data=request.data)
        if serializer.is_valid():
            with transaction.atomic():
                booking = serializer.save() # default status is INITIALIZED
                BookingOutboxEvent.objects.create(
                    event_type='pitch_booking_initiated',
                    payload=_outbox_payload_with_saga_meta(request, PitchBookingSerializer(booking).data),
                )
            response = Response(PitchBookingSerializer(booking).data, status=status.HTTP_201_CREATED)
            _store_idempotent_response(request, response)
            return response

        response = Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        _store_idempotent_response(request, response)
        return response

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        replayed = _get_replayed_response(request)
        if replayed:
            return replayed

        booking = self.get_object()
        if booking.status == 'CANCELLED':
            response = Response({'error': 'Already cancelled'}, status=400)
            _store_idempotent_response(request, response)
            return response
            
        with transaction.atomic():
            booking.status = 'CANCELLED'
            booking.save()
            
            # Record in history
            PitchBookingHistory.objects.create(
                booking=booking,
                action='CANCEL',
                old_slot_id=booking.pitch_slot_id
            )
            
            # Emit event for scheduling-service to release slot
            BookingOutboxEvent.objects.create(
                event_type='pitch_booking_cancelled',
                payload=_outbox_payload_with_saga_meta(
                    request,
                    {'booking_id': booking.id, 'pitch_slot_id': booking.pitch_slot_id},
                ),
            )
            
        response = Response({'success': True, 'message': 'Booking cancelled'})
        _store_idempotent_response(request, response)
        return response

class WaitlistViewSet(viewsets.ModelViewSet):
    queryset = Waitlist.objects.all()
    serializer_class = WaitlistSerializer
    permission_classes = [AllowAny]

class PitchBookingHistoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = PitchBookingHistory.objects.all()
    serializer_class = PitchBookingHistorySerializer
    permission_classes = [AllowAny]

@api_view(['GET'])
def health_check(request):
    return Response({'status': 'healthy', 'service': 'booking-service'})
