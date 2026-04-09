from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from django.db import transaction
import hashlib
import json
from .models import Notification, NotificationOutboxEvent, NotificationIdempotencyRecord
from .serializers import NotificationSerializer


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
    record = NotificationIdempotencyRecord.objects.filter(key=idempotency_key).first()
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
    NotificationIdempotencyRecord.objects.update_or_create(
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
    return Response({'status': 'healthy', 'service': 'notification-service'})

@api_view(['POST'])
def send_notification(request):
    """
    Internal API to send a notification to a user.
    Expected data: { "user_id": 1, "message": "hello", "notification_type": "info" }
    """
    replayed = _get_replayed_response(request)
    if replayed:
        return replayed

    user_id = request.data.get('user_id')
    message = request.data.get('message')
    notification_type = request.data.get('notification_type', 'info')

    if not user_id or not message:
        response = Response({'error': 'user_id and message are required'}, status=status.HTTP_400_BAD_REQUEST)
        _store_idempotent_response(request, response)
        return response

    with transaction.atomic():
        notif = Notification.objects.create(
            user_id=user_id,
            message=message,
            notification_type=notification_type,
        )

        NotificationOutboxEvent.objects.create(
            event_type='notification_created',
            payload=_outbox_payload_with_saga_meta(
                request,
                NotificationSerializer(notif).data,
            ),
        )

    # Send to WebSocket
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        f'notifications_{user_id}',
        {
            'type': 'send_notification',
            'message': message,
            'notification_type': notification_type
        }
    )

    response = Response(
        {'success': True, 'data': NotificationSerializer(notif).data},
        status=status.HTTP_201_CREATED,
    )
    _store_idempotent_response(request, response)
    return response


@api_view(['GET'])
def list_notifications(request):
    """
    Get all notifications for a specific user ID.
    Query Params: ?user_id=1
    """
    user_id = request.query_params.get('user_id')
    if not user_id:
        return Response({'error': 'user_id is required'}, status=status.HTTP_400_BAD_REQUEST)

    notifs = Notification.objects.filter(user_id=user_id).order_by('-created_at')[:50]
    serializer = NotificationSerializer(notifs, many=True)
    return Response({
        'success': True,
        'data': serializer.data
    })

@api_view(['PUT'])
def mark_as_read(request, pk):
    """
    Mark a notification as read.
    """
    replayed = _get_replayed_response(request)
    if replayed:
        return replayed

    try:
        with transaction.atomic():
            notif = Notification.objects.get(pk=pk)
            notif.is_read = True
            notif.save()

            NotificationOutboxEvent.objects.create(
                event_type='notification_read',
                payload=_outbox_payload_with_saga_meta(
                    request,
                    NotificationSerializer(notif).data,
                ),
            )

        response = Response({'success': True})
        _store_idempotent_response(request, response)
        return response
    except Notification.DoesNotExist:
        response = Response({'error': 'Not found'}, status=status.HTTP_404_NOT_FOUND)
        _store_idempotent_response(request, response)
        return response
