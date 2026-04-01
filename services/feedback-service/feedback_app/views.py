from rest_framework import viewsets, status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from .models import Feedback, InvestmentInterest, FeedbackOutboxEvent
from .serializers import FeedbackSerializer, InvestmentInterestSerializer
from django.db import transaction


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

class FeedbackViewSet(viewsets.ModelViewSet):
    """Investor evaluation reviews"""
    queryset = Feedback.objects.all()
    serializer_class = FeedbackSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        queryset = Feedback.objects.all().order_by('-created_at')
        booking_id = self.request.query_params.get('booking_id')
        investor_id = self.request.query_params.get('investor_id')

        if booking_id:
            queryset = queryset.filter(booking_id=booking_id)
        if investor_id:
            queryset = queryset.filter(investor_id=investor_id)

        return queryset

    def perform_create(self, serializer):
        with transaction.atomic():
            feedback = serializer.save()
            FeedbackOutboxEvent.objects.create(
                event_type='feedback_submitted',
                payload=_outbox_payload_with_saga_meta(self.request, FeedbackSerializer(feedback).data),
            )

class InvestmentInterestViewSet(viewsets.ModelViewSet):
    """Investor funding interest leads"""
    queryset = InvestmentInterest.objects.all()
    serializer_class = InvestmentInterestSerializer
    permission_classes = [AllowAny]

    def perform_create(self, serializer):
        with transaction.atomic():
            interest = serializer.save()
            FeedbackOutboxEvent.objects.create(
                event_type='investment_interest_tracked',
                payload=_outbox_payload_with_saga_meta(self.request, InvestmentInterestSerializer(interest).data),
            )

@api_view(['GET'])
def health_check(request):
    return Response({'status': 'healthy', 'service': 'feedback-service'})
