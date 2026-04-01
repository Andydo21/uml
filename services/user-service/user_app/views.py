"""User Service Views"""
from rest_framework import viewsets, status
from rest_framework.decorators import api_view, action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate, get_user_model
from django.db import transaction
from .models import UserOutboxEvent

from .serializers import UserSerializer, UserRegistrationSerializer

User = get_user_model()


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
    return Response({'status': 'healthy', 'service': 'user-service'})

@api_view(['POST'])
def register(request):
    """User registration"""
    serializer = UserRegistrationSerializer(data=request.data)
    if serializer.is_valid():
        with transaction.atomic():
            user = serializer.save()
            
            # Emit event via Outbox
            UserOutboxEvent.objects.create(
                event_type='user_created',
                payload=_outbox_payload_with_saga_meta(request, UserSerializer(user).data)
            )
            
        refresh = RefreshToken.for_user(user)
        access = refresh.access_token
        # Add custom claims
        access['role'] = user.role
        access['username'] = user.username
        access['email'] = user.email
        
        return Response({
            'success': True,
            'user': UserSerializer(user).data,
            'tokens': {
                'refresh': str(refresh),
                'access': str(access),
            }
        }, status=status.HTTP_201_CREATED)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
def login(request):
    """User login"""
    username = request.data.get('username')
    password = request.data.get('password')
    
    user = authenticate(request=request, username=username, password=password)
    
    if user is None:
        return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)
    
    if user.banned:
        return Response({'error': 'Account is banned'}, status=status.HTTP_403_FORBIDDEN)
    
    refresh = RefreshToken.for_user(user)
    access = refresh.access_token
    # Add custom claims
    access['role'] = user.role
    access['username'] = user.username
    access['email'] = user.email
    
    return Response({
        'success': True,
        'user': UserSerializer(user).data,
        'tokens': {
            'refresh': str(refresh),
            'access': str(access),
        }
    })

class UserViewSet(viewsets.ModelViewSet):
    """User CRUD operations - Trust BFF (no auth needed)"""
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [AllowAny]
    
    def perform_update(self, serializer):
        with transaction.atomic():
            user = serializer.save()
            UserOutboxEvent.objects.create(
                event_type='user_updated',
                payload=_outbox_payload_with_saga_meta(self.request, UserSerializer(user).data)
            )

    def perform_destroy(self, instance):
        with transaction.atomic():
            user_id = instance.id
            UserOutboxEvent.objects.create(
                event_type='user_deleted',
                payload=_outbox_payload_with_saga_meta(self.request, {'id': user_id})
            )
            instance.delete()

    def get_queryset(self):
        queryset = User.objects.all()
        search = self.request.query_params.get('search', None)
        
        if search:
            queryset = queryset.filter(
                username__icontains=search
            ) | queryset.filter(
                email__icontains=search
            )
        
        return queryset
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """User statistics"""
        total_users = User.objects.count()
        banned_users = User.objects.filter(banned=True).count()
        
        return Response({
            'total_users': total_users,
            'banned_users': banned_users,
            'active_users': total_users - banned_users
        })
