"""Admin BFF Views - Admin panel functionality"""
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status
import requests
import time
from threading import Lock
from urllib.parse import urlparse
from decouple import config
from functools import wraps


class CircuitOpenError(Exception):
    pass


class SimpleCircuitBreaker:
    def __init__(self, failure_threshold=3, recovery_timeout=20):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.opened_until = 0
        self._lock = Lock()

    def call(self, func, *args, **kwargs):
        now = time.time()
        with self._lock:
            if self.opened_until > now:
                raise CircuitOpenError('Circuit is open for this upstream service')
            if self.opened_until and self.opened_until <= now:
                self.failure_count = 0
                self.opened_until = 0

        try:
            response = func(*args, **kwargs)
        except Exception:
            with self._lock:
                self.failure_count += 1
                if self.failure_count >= self.failure_threshold:
                    self.opened_until = time.time() + self.recovery_timeout
            raise

        with self._lock:
            self.failure_count = 0
            self.opened_until = 0
        return response


class CircuitBreakerRequests:
    def __init__(self, base_client):
        self._base_client = base_client
        self.exceptions = base_client.exceptions
        self._breakers = {}
        self._breakers_lock = Lock()
        self._default_breaker = SimpleCircuitBreaker()

    def _service_key(self, url):
        host = urlparse(url).hostname
        return host or 'unknown-upstream'

    def _breaker_for(self, url):
        key = self._service_key(url)
        with self._breakers_lock:
            breaker = self._breakers.get(key)
            if not breaker:
                breaker = SimpleCircuitBreaker()
                self._breakers[key] = breaker
            return breaker

    def request(self, method, url, **kwargs):
        breaker = self._breaker_for(url)
        return breaker.call(self._base_client.request, method, url, **kwargs)

    def get(self, url, **kwargs):
        return self.request('GET', url, **kwargs)

    def post(self, url, **kwargs):
        return self.request('POST', url, **kwargs)

    def put(self, url, **kwargs):
        return self.request('PUT', url, **kwargs)

    def patch(self, url, **kwargs):
        return self.request('PATCH', url, **kwargs)

    def delete(self, url, **kwargs):
        return self.request('DELETE', url, **kwargs)

    def __getattr__(self, name):
        return getattr(self._base_client, name)


requests = CircuitBreakerRequests(requests)

def admin_required(f):
    @wraps(f)
    def decorated_function(request, *args, **kwargs):
        role = request.META.get('HTTP_X_ROLE', 'user')
        if role != 'admin':
            return Response(
                {'success': False, 'error': 'Unauthorized. Admin role required.'}, 
                status=status.HTTP_403_FORBIDDEN
            )
        return f(request, *args, **kwargs)
    return decorated_function

# Microservice URLs
# Microservice URLs
USER_SERVICE = config('USER_SERVICE_URL', default='http://user-service:4001')
STARTUP_SERVICE = config('STARTUP_SERVICE_URL', default='http://startup-service:4002')
SCHEDULING_SERVICE = config('SCHEDULING_SERVICE_URL', default='http://scheduling-service:4008')
BOOKING_SERVICE = config('BOOKING_SERVICE_URL', default='http://booking-service:4009')
MEETING_SERVICE = config('MEETING_SERVICE_URL', default='http://meeting-service:4010')
FEEDBACK_SERVICE = config('FEEDBACK_SERVICE_URL', default='http://feedback-service:4011')



def get_user_from_gateway(request):
    """Get user info from API Gateway headers."""
    user_id = request.META.get('HTTP_X_USER_ID')
    username = request.META.get('HTTP_X_USERNAME', '')
    role = request.META.get('HTTP_X_ROLE', 'user')
    if user_id: return int(user_id), username, role
    return None, None, None


@api_view(['GET'])
@permission_classes([AllowAny])
def health_check(request):
    return Response({'status': 'healthy', 'service': 'admin-bff'})

@api_view(['GET'])
@permission_classes([AllowAny])
def debug_meta(request):
    return Response({
        'HTTP_X_ROLE': request.META.get('HTTP_X_ROLE'),
        'HTTP_AUTHORIZATION': request.META.get('HTTP_AUTHORIZATION'),
        'ALL_HEADERS': {k: str(v) for k, v in request.META.items() if k.startswith('HTTP_')},
    })



@api_view(['GET'])
@permission_classes([AllowAny])
@admin_required
def dashboard(request):
    """Admin dashboard statistics aggregator"""
    try:
        # Get stats from multiple services
        users_stats = requests.get(f'{USER_SERVICE}/users/stats/', timeout=5).json()
        startup_stats = requests.get(f'{STARTUP_SERVICE}/startups/stats/', timeout=5).json()
        
        # Get counts for bookings/pitches
        try:
            booking_res = requests.get(f'{BOOKING_SERVICE}/api/pitch-requests/', timeout=5)
            if booking_res.status_code == 200:
                booking_data = booking_res.json()
                pitch_count = len(booking_data) if isinstance(booking_data, list) else booking_data.get('count', len(booking_data.get('results', [])))
                booking_stats = {'total_pitch_requests': pitch_count}
            else:
                booking_stats = {'total_pitch_requests': 0}
        except Exception:
            booking_stats = {'total_pitch_requests': 0}
        
        return Response({
            'success': True,
            'data': {
                'users': users_stats,
                'startups': startup_stats,
                'pitches': booking_stats,
                'system_health': 'All services online'
            }
        })
    except Exception as e:
        return Response({'success': False, 'error': str(e)}, status=500)


@api_view(['GET', 'POST'])
@permission_classes([AllowAny])
def startups(request):
    """List startups with enriched Owner details (Aggregation)"""
    if request.method == 'POST':
        role = request.META.get('HTTP_X_ROLE', 'user')
        if role != 'admin':
            return Response({'error': 'Admin only'}, status=403)
            
    try:
        if request.method == 'GET':
            # 1. Get fundamental startup list
            res = requests.get(f'{STARTUP_SERVICE}/startups/', params=request.GET.dict(), timeout=5)
            data = res.json()
            
            # 2. Aggregate: Enrich each startup with owner info from User Service
            # In a real system, we'd use a more efficient batching approach
            enriched_startups = []
            startup_list = data if isinstance(data, list) else data.get('results', [])
            
            for startup in startup_list:
                owner_id = startup.get('owner_id')
                if owner_id:
                    try:
                        user_res = requests.get(f'{USER_SERVICE}/users/{owner_id}/', timeout=2)
                        if user_res.status_code == 200:
                            startup['owner_details'] = user_res.json()
                    except:
                        startup['owner_details'] = None
                enriched_startups.append(startup)
            
            if isinstance(data, list):
                return Response(enriched_startups)
            else:
                data['results'] = enriched_startups
                return Response(data)
                
        elif request.method == 'POST':
            res = requests.post(f'{STARTUP_SERVICE}/startups/', json=request.data, timeout=5)
            return Response(res.json(), status=res.status_code)
    except Exception as e: return Response({'error': str(e)}, status=500)


@api_view(['PUT', 'DELETE'])
@permission_classes([AllowAny])
@admin_required
def startup_detail(request, startup_id):
    try:
        if request.method == 'PUT':
            res = requests.put(f'{STARTUP_SERVICE}/startups/{startup_id}/', json=request.data, timeout=5)
            return Response(res.json(), status=res.status_code)
        elif request.method == 'DELETE':
            res = requests.delete(f'{STARTUP_SERVICE}/startups/{startup_id}/', timeout=5)
            return Response(res.json() if res.content else {'success': True}, status=res.status_code)
    except Exception as e: return Response({'error': str(e)}, status=500)


@api_view(['POST'])
@permission_classes([AllowAny])
@admin_required
def approve_startup(request, startup_id):
    try:
        res = requests.post(f'{STARTUP_SERVICE}/startups/{startup_id}/approve/', timeout=5)
        return Response(res.json(), status=res.status_code)
    except Exception as e: return Response({'error': str(e)}, status=500)


@api_view(['POST'])
@permission_classes([AllowAny])
@admin_required
def reject_startup(request, startup_id):
    try:
        res = requests.post(f'{STARTUP_SERVICE}/startups/{startup_id}/reject/', timeout=5)
        return Response(res.json(), status=res.status_code)
    except Exception as e: return Response({'error': str(e)}, status=500)


@api_view(['GET'])
@permission_classes([AllowAny])
@admin_required
def pitch_slots(request):
    try:
        res = requests.get(f'{SCHEDULING_SERVICE}/pitch-slots/', params=request.GET.dict(), timeout=5)
        return Response(res.json(), status=res.status_code)
    except Exception as e: return Response({'error': str(e)}, status=500)


@api_view(['PUT', 'PATCH'])
@permission_classes([AllowAny])
@admin_required
def pitch_slot_status(request, slot_id):
    """Update pitch slot status (Approve/Reject)"""
    try:
        res = requests.patch(f'{SCHEDULING_SERVICE}/pitch-slots/{slot_id}/update_status/', json=request.data, timeout=5)
        return Response(res.json(), status=res.status_code)
    except Exception as e: return Response({'error': str(e)}, status=500)


@api_view(['GET'])
@permission_classes([AllowAny])
@admin_required
def pitch_requests(request):
    """Fetch pitch requests from Booking Service"""
    try:
        res = requests.get(f'{BOOKING_SERVICE}/api/pitch-requests/', params=request.GET.dict(), timeout=5)
        return Response(res.json(), status=res.status_code)
    except Exception as e: return Response({'error': str(e)}, status=500)

@api_view(['POST'])
@permission_classes([AllowAny])
@admin_required
def approve_pitch(request, pitch_id):
    try:
        res = requests.post(f'{BOOKING_SERVICE}/api/pitch-requests/{pitch_id}/approve/', timeout=5)
        return Response(res.json(), status=res.status_code)
    except Exception as e: return Response({'error': str(e)}, status=500)

@api_view(['POST'])
@permission_classes([AllowAny])
@admin_required
def reject_pitch(request, pitch_id):
    try:
        res = requests.post(f'{BOOKING_SERVICE}/api/pitch-requests/{pitch_id}/reject/', timeout=5)
        return Response(res.json(), status=res.status_code)
    except Exception as e: return Response({'error': str(e)}, status=500)

@api_view(['GET'])
@permission_classes([AllowAny])
@admin_required
def users(request):
    """List users with aggregated Startup counts"""
    try:
        res = requests.get(f'{USER_SERVICE}/users/', params=request.GET.dict(), timeout=5)
        users_data = res.json()
        
        # Aggregate: Count startups for each user
        enriched_users = []
        user_list = users_data if isinstance(users_data, list) else users_data.get('results', [])
        
        for user in user_list:
            try:
                # Query startups by owner_id
                s_res = requests.get(f'{STARTUP_SERVICE}/startups/?owner_id={user["id"]}', timeout=2)
                if s_res.status_code == 200:
                    s_data = s_res.json()
                    user['startup_count'] = len(s_data) if isinstance(s_data, list) else s_data.get('count', 0)
            except:
                user['startup_count'] = 0
            enriched_users.append(user)
            
        if isinstance(users_data, list):
            return Response(enriched_users)
        else:
            users_data['results'] = enriched_users
            return Response(users_data)
    except Exception as e: return Response({'error': str(e)}, status=500)


@api_view(['GET'])
@permission_classes([AllowAny])
@admin_required
def user_detail(request, user_id):
    """Aggregate User details, their Startups, and Bookings"""
    try:
        # 1. Basic User Info
        user_res = requests.get(f'{USER_SERVICE}/users/{user_id}/', timeout=5)
        if user_res.status_code != 200:
            return Response(user_res.json(), status=user_res.status_code)
        
        user_info = user_res.json()
        
        # 2. User's Startups
        try:
            startup_res = requests.get(f'{STARTUP_SERVICE}/startups/?owner_id={user_id}', timeout=5)
            user_info['startups'] = startup_res.json() if startup_res.status_code == 200 else []
        except:
            user_info['startups'] = []
            
        # 3. User's Pitch Slots (if they are an investor or founder involved)
        try:
            slot_res = requests.get(f'{SCHEDULING_SERVICE}/pitch-slots/?user_id={user_id}', timeout=5)
            user_info['pitch_slots'] = slot_res.json() if slot_res.status_code == 200 else []
        except:
            user_info['pitch_slots'] = []
            
        return Response({
            'success': True,
            'data': user_info
        })
    except Exception as e: return Response({'error': str(e)}, status=500)


@api_view(['PUT'])
@permission_classes([AllowAny])
@admin_required
def user_ban(request, user_id):
    """Generic update for user (often used for banning)"""
    try:
        res = requests.put(f'{USER_SERVICE}/users/{user_id}/', json=request.data, timeout=5)
        return Response(res.json(), status=res.status_code)
    except Exception as e: return Response({'error': str(e)}, status=500)


@api_view(['POST'])
@permission_classes([AllowAny])
@admin_required
def approve_startup(request, startup_id):
    """Approve startup via Startup Service"""
    try:
        res = requests.post(f'{STARTUP_SERVICE}/startups/{startup_id}/approve/', timeout=5)
        return Response(res.json(), status=res.status_code)
    except Exception as e: return Response({'error': str(e)}, status=500)


@api_view(['POST'])
@permission_classes([AllowAny])
@admin_required
def reject_startup(request, startup_id):
    """Reject startup via Startup Service"""
    try:
        res = requests.post(f'{STARTUP_SERVICE}/startups/{startup_id}/reject/', timeout=5)
        return Response(res.json(), status=res.status_code)
    except Exception as e: return Response({'error': str(e)}, status=500)


@api_view(['POST'])
@permission_classes([AllowAny])
@admin_required
def block_user(request, user_id):
    """Block user (banned=True)"""
    try:
        res = requests.patch(f'{USER_SERVICE}/users/{user_id}/', json={'banned': True}, timeout=5)
        return Response(res.json(), status=res.status_code)
    except Exception as e: return Response({'error': str(e)}, status=500)


@api_view(['POST'])
@permission_classes([AllowAny])
@admin_required
def unblock_user(request, user_id):
    """Unblock user (banned=False)"""
    try:
        res = requests.patch(f'{USER_SERVICE}/users/{user_id}/', json={'banned': False}, timeout=5)
        return Response(res.json(), status=res.status_code)
    except Exception as e: return Response({'error': str(e)}, status=500)


