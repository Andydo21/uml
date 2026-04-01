from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view
from rest_framework.response import Response
from django.db.models import Sum, Count
import random
from django.db import transaction
import hashlib
import json
from .models import Payment, FundingOutboxEvent, FundingIdempotencyRecord
from .serializers import (
    PaymentSerializer, 
    PaymentCreateSerializer,
    PaymentProcessSerializer,
    PaymentStatusUpdateSerializer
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
    record = FundingIdempotencyRecord.objects.filter(key=idempotency_key).first()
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
    FundingIdempotencyRecord.objects.update_or_create(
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


@api_view(['GET'])
def health_check(request):
    return Response({'status': 'healthy', 'service': 'funding-service'})

class PaymentViewSet(viewsets.ModelViewSet):
    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer
    
    def get_serializer_class(self):
        if self.action == 'create':
            return PaymentCreateSerializer
        elif self.action == 'process':
            return PaymentProcessSerializer
        elif self.action == 'update_status':
            return PaymentStatusUpdateSerializer
        return PaymentSerializer
    
    def list(self, request):
        queryset = self.get_queryset()
        
        user_id = request.query_params.get('user_id')
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        
        reference_id = request.query_params.get('reference_id')
        if reference_id:
            queryset = queryset.filter(reference_id=reference_id)
        
        status_filter = request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response({'success': True, 'data': serializer.data})
    
    def create(self, request):
        replayed = _get_replayed_response(request)
        if replayed:
            return replayed

        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            with transaction.atomic():
                payment = serializer.save()
                FundingOutboxEvent.objects.create(
                    event_type='payment_initiated',
                    payload=_outbox_payload_with_saga_meta(request, PaymentSerializer(payment).data)
                )
            response = Response({
                'success': True,
                'message': 'Payment created successfully',
                'data': PaymentSerializer(payment).data
            }, status=status.HTTP_201_CREATED)
            _store_idempotent_response(request, response)
            return response
        
        response = Response({'success': False, 'errors': serializer.errors}, status=400)
        _store_idempotent_response(request, response)
        return response
    
    @action(detail=False, methods=['post'])
    def process(self, request):
        replayed = _get_replayed_response(request)
        if replayed:
            return replayed

        payment_id = request.data.get('payment_id')
        if not payment_id:
            response = Response({'error': 'payment_id is required'}, status=400)
            _store_idempotent_response(request, response)
            return response
        
        try:
            payment = Payment.objects.get(id=payment_id)
            if payment.status != 'pending':
                response = Response({'error': f'Payment is already {payment.status}'}, status=400)
                _store_idempotent_response(request, response)
                return response
            
            with transaction.atomic():
                payment.status = 'processing'
                payment.save()
                
                is_successful = random.random() < 0.9
                if is_successful:
                    payment.status = 'completed'
                    payment.error_message = None
                    message = 'Payment processed successfully'
                else:
                    payment.status = 'failed'
                    payment.error_message = 'Insufficient funds'
                    message = 'Payment processing failed'
                
                payment.save()
                
                # Emit event via Outbox
                FundingOutboxEvent.objects.create(
                    event_type=f'payment_{payment.status}',
                    payload=_outbox_payload_with_saga_meta(request, PaymentSerializer(payment).data)
                )
            response = Response({'success': is_successful, 'message': message, 'data': PaymentSerializer(payment).data})
            _store_idempotent_response(request, response)
            return response
        except Payment.DoesNotExist:
            response = Response({'error': 'Payment not found'}, status=404)
            _store_idempotent_response(request, response)
            return response
    
    @action(detail=True, methods=['post'])
    def refund(self, request, pk=None):
        replayed = _get_replayed_response(request)
        if replayed:
            return replayed

        try:
            with transaction.atomic():
                payment = self.get_object()
                if payment.status != 'completed':
                    response = Response({'error': 'Only completed payments can be refunded'}, status=400)
                    _store_idempotent_response(request, response)
                    return response
                
                payment.status = 'refunded'
                payment.save()
                
                # Emit event via Outbox
                FundingOutboxEvent.objects.create(
                    event_type='payment_refunded',
                    payload=_outbox_payload_with_saga_meta(request, PaymentSerializer(payment).data)
                )
            response = Response({'success': True, 'data': PaymentSerializer(payment).data})
            _store_idempotent_response(request, response)
            return response
        except Payment.DoesNotExist:
            response = Response({'error': 'Payment not found'}, status=404)
            _store_idempotent_response(request, response)
            return response
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        total_payments = Payment.objects.count()
        status_counts = Payment.objects.values('status').annotate(count=Count('id'))
        total_revenue = Payment.objects.filter(status='completed').aggregate(total=Sum('amount'))['total'] or 0
        success_rate = (Payment.objects.filter(status='completed').count() / total_payments * 100) if total_payments > 0 else 0
        
        return Response({
            'success': True,
            'data': {
                'total_payments': total_payments,
                'status_breakdown': list(status_counts),
                'total_revenue': float(total_revenue),
                'success_rate': round(success_rate, 2)
            }
        })
