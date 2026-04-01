from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from django.db import transaction
from .models import AvailabilityTemplate, PitchSlot, SchedulingOutboxEvent
from .serializers import (
    AvailabilityTemplateSerializer, 
    PitchSlotSerializer, 
    PitchSlotStatusUpdateSerializer
)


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

class AvailabilityTemplateViewSet(viewsets.ModelViewSet):
    """Availability templates for investors"""
    queryset = AvailabilityTemplate.objects.all()
    serializer_class = AvailabilityTemplateSerializer
    permission_classes = [AllowAny]

    def perform_create(self, serializer):
        with transaction.atomic():
            template = serializer.save()
            SchedulingOutboxEvent.objects.create(
                event_type='availability_template_created',
                payload=_outbox_payload_with_saga_meta(self.request, AvailabilityTemplateSerializer(template).data),
            )

    def perform_update(self, serializer):
        with transaction.atomic():
            template = serializer.save()
            SchedulingOutboxEvent.objects.create(
                event_type='availability_template_updated',
                payload=_outbox_payload_with_saga_meta(self.request, AvailabilityTemplateSerializer(template).data),
            )

    def perform_destroy(self, instance):
        with transaction.atomic():
            template_id = instance.id
            SchedulingOutboxEvent.objects.create(
                event_type='availability_template_deleted',
                payload=_outbox_payload_with_saga_meta(self.request, {'id': template_id}),
            )
            instance.delete()

    @action(detail=False, methods=['get'])
    def by_investor(self, request):
        investor_id = request.query_params.get('investor_id')
        if not investor_id:
            return Response({'error': 'investor_id is required'}, status=400)
        templates = AvailabilityTemplate.objects.filter(investor_id=investor_id)
        serializer = self.get_serializer(templates, many=True)
        return Response(serializer.data)

class PitchSlotViewSet(viewsets.ModelViewSet):
    """Investor availability slots"""
    queryset = PitchSlot.objects.all()
    serializer_class = PitchSlotSerializer
    permission_classes = [AllowAny]

    def perform_create(self, serializer):
        with transaction.atomic():
            slot = serializer.save()
            SchedulingOutboxEvent.objects.create(
                event_type='pitch_slot_created',
                payload=_outbox_payload_with_saga_meta(self.request, PitchSlotSerializer(slot).data),
            )

    def perform_update(self, serializer):
        with transaction.atomic():
            slot = serializer.save()
            SchedulingOutboxEvent.objects.create(
                event_type='pitch_slot_updated',
                payload=_outbox_payload_with_saga_meta(self.request, PitchSlotSerializer(slot).data),
            )

    def perform_destroy(self, instance):
        with transaction.atomic():
            slot_id = instance.id
            SchedulingOutboxEvent.objects.create(
                event_type='pitch_slot_deleted',
                payload=_outbox_payload_with_saga_meta(self.request, {'id': slot_id}),
            )
            instance.delete()

    def get_serializer_class(self):
        if self.action == 'update_status':
            return PitchSlotStatusUpdateSerializer
        return PitchSlotSerializer

    def get_queryset(self):
        queryset = PitchSlot.objects.all()
        investor_id = self.request.query_params.get('investor_id')
        status_filter = self.request.query_params.get('status')

        if investor_id:
            queryset = queryset.filter(investor_id=investor_id)
        if status_filter:
            queryset = queryset.filter(status=status_filter)

        return queryset

    @action(detail=True, methods=['patch'])
    def update_status(self, request, pk=None):
        slot = self.get_object()
        serializer = PitchSlotStatusUpdateSerializer(data=request.data)
        if serializer.is_valid():
            with transaction.atomic():
                slot.status = serializer.validated_data['status']
                slot.save()
                SchedulingOutboxEvent.objects.create(
                    event_type='pitch_slot_status_updated',
                    payload=_outbox_payload_with_saga_meta(request, PitchSlotSerializer(slot).data),
                )
            return Response({'success': True, 'status': slot.status})
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['get'])
    def stats(self, request):
        total = PitchSlot.objects.count()
        booked = PitchSlot.objects.filter(status='BOOKED').count()
        return Response({
            'total_slots': total,
            'booked_slots': booked,
            'available_slots': total - booked
        })

@api_view(['GET'])
def health_check(request):
    return Response({'status': 'healthy', 'service': 'scheduling-service'})
