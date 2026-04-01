from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view
from rest_framework.response import Response
from django.utils import timezone
from django.db import transaction
from .models import EventResource, ResourceReservation, ResourceOutboxEvent
from .serializers import (
    EventResourceSerializer,
    ResourceReservationSerializer,
    ReserveResourceSerializer,
    ReleaseResourceSerializer,
    UpdateResourceStockSerializer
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


@api_view(['GET'])
def health_check(request):
    return Response({'status': 'healthy', 'service': 'resource-service'})

class EventResourceViewSet(viewsets.ModelViewSet):
    """Management of event resources (Demo booths, equipment)"""
    queryset = EventResource.objects.all()
    serializer_class = EventResourceSerializer

    def perform_create(self, serializer):
        with transaction.atomic():
            resource = serializer.save()
            ResourceOutboxEvent.objects.create(
                event_type='resource_created',
                payload=_outbox_payload_with_saga_meta(self.request, EventResourceSerializer(resource).data),
            )

    def perform_update(self, serializer):
        with transaction.atomic():
            resource = serializer.save()
            ResourceOutboxEvent.objects.create(
                event_type='resource_updated',
                payload=_outbox_payload_with_saga_meta(self.request, EventResourceSerializer(resource).data),
            )

    def perform_destroy(self, instance):
        with transaction.atomic():
            resource_id = instance.id
            instance.delete()
            ResourceOutboxEvent.objects.create(
                event_type='resource_deleted',
                payload=_outbox_payload_with_saga_meta(self.request, {'id': resource_id}),
            )
    
    def list(self, request):
        """Get all event resources"""
        queryset = self.get_queryset()
        
        # Filter by startup
        startup_id = request.query_params.get('startup_id')
        if startup_id:
            queryset = queryset.filter(startup_id=startup_id)
        
        # Filter low stock
        low_stock = request.query_params.get('low_stock')
        if low_stock == 'true':
            queryset = [res for res in queryset if res.available_quantity <= res.reorder_level]
        
        serializer = self.get_serializer(queryset, many=True)
        return Response({
            'success': True,
            'data': serializer.data
        })
    
    def retrieve(self, request, pk=None):
        """Get resource details for a startup"""
        try:
            if pk.isdigit():
                resource = EventResource.objects.get(id=pk)
            else:
                resource = EventResource.objects.get(startup_id=pk)
            
            serializer = self.get_serializer(resource)
            return Response({
                'success': True,
                'data': serializer.data
            })
        except EventResource.DoesNotExist:
            return Response({
                'success': False,
                'error': 'Resource not found'
            }, status=status.HTTP_404_NOT_FOUND)
    
    @action(detail=False, methods=['post'])
    def reserve(self, request):
        """Reserve resource for a booking"""
        serializer = ReserveResourceSerializer(data=request.data)
        
        if serializer.is_valid():
            with transaction.atomic():
                reservation = serializer.save()
                ResourceOutboxEvent.objects.create(
                    event_type='resource_reserved',
                    payload=_outbox_payload_with_saga_meta(request, ResourceReservationSerializer(reservation).data),
                )
            return Response({
                'success': True,
                'message': 'Resource reserved successfully',
                'data': ResourceReservationSerializer(reservation).data
            }, status=status.HTTP_201_CREATED)
        
        return Response({
            'success': False,
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['post'])
    def release(self, request):
        """Release reserved resource"""
        serializer = ReleaseResourceSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response({
                'success': False,
                'errors': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if 'reservation_id' in serializer.validated_data:
            reservations = ResourceReservation.objects.filter(
                id=serializer.validated_data['reservation_id'],
                status='active'
            )
        else:
            reservations = ResourceReservation.objects.filter(
                booking_id=serializer.validated_data['booking_id'],
                status='active'
            )
        
        if not reservations.exists():
            return Response({
                'success': False,
                'error': 'No active reservations found'
            }, status=status.HTTP_404_NOT_FOUND)
        
        released_count = 0
        with transaction.atomic():
            for reservation in reservations:
                resource = reservation.resource
                resource.available_quantity += reservation.quantity
                resource.reserved_quantity -= reservation.quantity
                resource.save()
                
                reservation.status = 'released'
                reservation.save()
                released_count += 1

            ResourceOutboxEvent.objects.create(
                event_type='resource_released',
                payload=_outbox_payload_with_saga_meta(
                    request,
                    {'released_count': released_count, 'booking_id': serializer.validated_data.get('booking_id')},
                ),
            )
        
        return Response({
            'success': True,
            'message': f'{released_count} reservation(s) released successfully'
        })
    
    @action(detail=False, methods=['post'])
    def fulfill(self, request):
        """Fulfill reserved resource"""
        booking_id = request.data.get('booking_id')
        
        if not booking_id:
            return Response({
                'success': False,
                'error': 'booking_id is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        reservations = ResourceReservation.objects.filter(
            booking_id=booking_id,
            status='active'
        )
        
        if not reservations.exists():
            return Response({
                'success': False,
                'error': 'No active reservations found for this booking'
            }, status=status.HTTP_404_NOT_FOUND)
        
        fulfilled_count = 0
        with transaction.atomic():
            for reservation in reservations:
                resource = reservation.resource
                resource.reserved_quantity -= reservation.quantity
                resource.save()
                
                reservation.status = 'fulfilled'
                reservation.save()
                fulfilled_count += 1

            ResourceOutboxEvent.objects.create(
                event_type='resource_fulfilled',
                payload=_outbox_payload_with_saga_meta(
                    request,
                    {'fulfilled_count': fulfilled_count, 'booking_id': booking_id},
                ),
            )
        
        return Response({
            'success': True,
            'message': f'{fulfilled_count} reservation(s) fulfilled successfully'
        })
    
    @action(detail=False, methods=['post'])
    def update_stock(self, request):
        serializer = UpdateResourceStockSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                'success': False,
                'errors': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        
        startup_id = serializer.validated_data['startup_id']
        quantity = serializer.validated_data['quantity']
        operation = serializer.validated_data['operation']
        
        try:
            with transaction.atomic():
                resource = EventResource.objects.get(startup_id=startup_id)
                if operation == 'add':
                    resource.available_quantity += quantity
                elif operation == 'subtract':
                    if resource.available_quantity >= quantity:
                        resource.available_quantity -= quantity
                    else:
                        return Response({'error': 'Not enough stock'}, status=400)
                else:
                    resource.available_quantity = quantity
                
                resource.last_restocked = timezone.now()
                resource.save()

                ResourceOutboxEvent.objects.create(
                    event_type='resource_stock_updated',
                    payload=_outbox_payload_with_saga_meta(request, EventResourceSerializer(resource).data),
                )
            return Response({'success': True, 'data': EventResourceSerializer(resource).data})
        except EventResource.DoesNotExist:
            return Response({'error': 'Resource not found'}, status=404)

class ResourceReservationViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = ResourceReservation.objects.all()
    serializer_class = ResourceReservationSerializer
    
    def list(self, request):
        queryset = self.get_queryset()
        booking_id = request.query_params.get('booking_id')
        if booking_id:
            queryset = queryset.filter(booking_id=booking_id)
        
        status_filter = request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response({'success': True, 'data': serializer.data})
