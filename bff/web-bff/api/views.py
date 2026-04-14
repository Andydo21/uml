"""Web BFF Views - Aggregates data from multiple microservices"""
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
import requests
import time
from threading import Lock
from urllib.parse import urlparse
from functools import wraps
from decouple import config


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

# Microservice URLs
USER_SERVICE = config('USER_SERVICE_URL', default='http://user-service:4001')
SCHEDULING_SERVICE = config('SCHEDULING_SERVICE_URL', default='http://scheduling-service:4008')
BOOKING_SERVICE = config('BOOKING_SERVICE_URL', default='http://booking-service:4009')
MEETING_SERVICE = config('MEETING_SERVICE_URL', default='http://meeting-service:4010')
STARTUP_SERVICE = config('STARTUP_SERVICE_URL', default='http://startup-service:4002')
FEEDBACK_SERVICE = config('FEEDBACK_SERVICE_URL', default='http://feedback-service:4011')
FUNDING_SERVICE = config('FUNDING_SERVICE_URL', default='http://funding-service:4004')


@api_view(['GET'])
@permission_classes([AllowAny])
def health_check(request):
    return Response({'status': 'healthy', 'service': 'web-bff'})

def role_required(allowed_roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(request, *args, **kwargs):
            role = request.META.get('HTTP_X_ROLE', 'user')
            if role not in allowed_roles:
                return Response(
                    {'success': False, 'error': f'Unauthorized. {allowed_roles} role required.'}, 
                    status=status.HTTP_403_FORBIDDEN
                )
            return f(request, *args, **kwargs)
        return decorated_function
    return decorator

@api_view(['GET'])
@permission_classes([AllowAny])
def home_page(request):
    """Aggregate core booking flow data for the web dashboard."""
    try:
        pitch_res = requests.get(
            f'{BOOKING_SERVICE}/api/pitch-requests/',
            headers={'Accept': 'application/json'},
            timeout=5,
        )
        slot_res = requests.get(
            f'{SCHEDULING_SERVICE}/pitch-slots/',
            headers={'Accept': 'application/json'},
            timeout=5,
        )
        meeting_res = requests.get(
            f'{MEETING_SERVICE}/meetings/',
            headers={'Accept': 'application/json'},
            timeout=5,
        )

        pitch_data = pitch_res.json() if pitch_res.status_code == 200 else []
        slots_data = slot_res.json() if slot_res.status_code == 200 else []
        meetings_data = meeting_res.json() if meeting_res.status_code == 200 else []

        if isinstance(pitch_data, dict) and 'results' in pitch_data:
            pitch_data = pitch_data['results']
        if isinstance(slots_data, dict) and 'results' in slots_data:
            slots_data = slots_data['results']
        if isinstance(meetings_data, dict) and 'results' in meetings_data:
            meetings_data = meetings_data['results']

        return Response({
            'success': True,
            'data': {
                'pitchRequests': pitch_data,
                'pitchSlots': slots_data,
                'meetings': meetings_data,
            },
        })
    except Exception as e:
        return Response({'success': False, 'error': str(e)}, status=500)

@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    """Proxy login request to User Service"""
    try:
        res = requests.post(f'{USER_SERVICE}/login/', json=request.data, timeout=5)
        try:
            data = res.json()
            return Response(data, status=res.status_code)
        except:
            return Response({'success': False, 'message': res.text}, status=res.status_code)
    except Exception as e:
        return Response({'success': False, 'message': str(e)}, status=500)

@api_view(['POST'])
@permission_classes([AllowAny])
def register(request):
    """Proxy registration request to User Service"""
    try:
        res = requests.post(f'{USER_SERVICE}/register/', json=request.data, timeout=5)
        try:
            return Response(res.json(), status=res.status_code)
        except:
            return Response({'success': False, 'message': res.text}, status=res.status_code)
    except Exception as e:
        return Response({'success': False, 'message': str(e)}, status=500)

@api_view(['POST'])
@role_required(['startup', 'admin', 'investor', 'user']) # Allow any authenticated role for now, or just require token
def submit_pitch_request(request):
    """Proxy to booking-service to submit a pitch request"""
    try:
        response = requests.post(f"{BOOKING_SERVICE}/api/pitch-requests/", json=request.data, timeout=5)
        response.raise_for_status()
        return Response({'success': True, 'data': response.json(), 'id': response.json().get('id')})
    except requests.exceptions.RequestException as e:
        return Response({'success': False, 'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
@role_required(['startup', 'admin', 'investor', 'user'])
def list_pitch_requests(request):
    """Proxy to booking-service to get pitch requests"""
    try:
        # Optionally filter by startup_id if provided
        params = request.query_params
        response = requests.get(f"{BOOKING_SERVICE}/api/pitch-requests/", params=params, timeout=5)
        response.raise_for_status()
        
        # booking-service might return heavily paginated data or just a list
        data = response.json()
        results = data.get('results', data) if isinstance(data, dict) else data
        return Response({'success': True, 'data': results})
    except requests.exceptions.RequestException as e:
        return Response({'success': False, 'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
@role_required(['admin', 'investor'])
def approve_pitch_request(request, request_id):
    """Proxy to booking-service to approve a pitch request"""
    try:
        response = requests.post(f"{BOOKING_SERVICE}/api/pitch-requests/{request_id}/approve/", timeout=5)
        response.raise_for_status()
        return Response({'success': True, 'data': response.json()})
    except requests.exceptions.RequestException as e:
        return Response({'success': False, 'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
@role_required(['admin', 'investor'])
def reject_pitch_request(request, request_id):
    """Proxy to booking-service to reject a pitch request"""
    try:
        response = requests.post(f"{BOOKING_SERVICE}/api/pitch-requests/{request_id}/reject/", timeout=5)
        response.raise_for_status()
        return Response({'success': True, 'data': response.json()})
    except requests.exceptions.RequestException as e:
        return Response({'success': False, 'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
@permission_classes([AllowAny])
def list_pitch_slots(request):
    try:
        res = requests.get(
            f'{SCHEDULING_SERVICE}/pitch-slots/',
            headers={'Accept': 'application/json'},
            timeout=5,
        )
        try:
            payload = res.json()
        except ValueError:
            payload = {
                'error': 'Invalid upstream response from scheduling-service',
                'upstream_status': res.status_code,
                'upstream_body': res.text[:500],
            }
            return Response(payload, status=502)

        return Response(payload, status=res.status_code)
    except Exception as e:
        return Response({'error': str(e)}, status=500)

@api_view(['POST', 'PATCH'])
@permission_classes([AllowAny])
def book_pitch_slot(request, slot_id):
    try:
        payload = {'status': 'BOOKED'}
        if isinstance(getattr(request, 'data', None), dict):
            payload.update({k: v for k, v in request.data.items() if k != 'status'})

        # scheduling-service exposes DRF action: /pitch-slots/{id}/update_status/
        res = requests.patch(
            f'{SCHEDULING_SERVICE}/pitch-slots/{slot_id}/update_status/',
            headers={'Accept': 'application/json'},
            json=payload,
            timeout=5,
        )

        try:
            body = res.json()
        except ValueError:
            body = {
                'error': 'Invalid upstream response from scheduling-service',
                'upstream_status': res.status_code,
                'upstream_body': res.text[:500],
            }
            return Response(body, status=502)

        if res.status_code in (200, 202):
            return Response({'success': True, 'slot_id': slot_id, 'result': body}, status=200)

        return Response(body, status=res.status_code)
    except Exception as e:
        return Response({'error': str(e)}, status=500)

@api_view(['GET'])
@permission_classes([AllowAny])
def list_meetings(request):
    try:
        res = requests.get(
            f'{MEETING_SERVICE}/meetings/',
            headers={'Accept': 'application/json'},
            timeout=5,
        )
        try:
            payload = res.json()
        except ValueError:
            payload = {
                'error': 'Invalid upstream response from meeting-service',
                'upstream_status': res.status_code,
                'upstream_body': res.text[:500],
            }
            return Response(payload, status=502)

        return Response(payload, status=res.status_code)
    except Exception as e:
        return Response({'error': str(e)}, status=500)


@api_view(['GET'])
@permission_classes([AllowAny])
def list_startups(request):
    try:
        res = requests.get(f'{STARTUP_SERVICE}/startups/', params=request.query_params, timeout=5)
        return Response(res.json(), status=res.status_code)
    except Exception as e:
        return Response({'error': str(e)}, status=500)


@api_view(['GET'])
@permission_classes([AllowAny])
def startup_detail(request, startup_id):
    try:
        res = requests.get(f'{STARTUP_SERVICE}/startups/{startup_id}/', timeout=5)
        return Response(res.json(), status=res.status_code)
    except Exception as e:
        return Response({'error': str(e)}, status=500)


@api_view(['GET', 'POST'])
@permission_classes([AllowAny])
def startup_reviews(request, startup_id):
    try:
        if request.method == 'GET':
            res = requests.get(f'{STARTUP_SERVICE}/startups/{startup_id}/reviews/', timeout=5)
            return Response(res.json(), status=res.status_code)

        payload = dict(request.data)
        payload.setdefault('startup_id', startup_id)
        res = requests.post(f'{FEEDBACK_SERVICE}/feedbacks/', json=payload, timeout=5)
        return Response(res.json(), status=res.status_code)
    except Exception as e:
        return Response({'error': str(e)}, status=500)


@api_view(['GET'])
@permission_classes([AllowAny])
def list_feedbacks(request):
    try:
        res = requests.get(f'{FEEDBACK_SERVICE}/feedbacks/', params=request.query_params, timeout=5)
        return Response(res.json(), status=res.status_code)
    except Exception as e:
        return Response({'error': str(e)}, status=500)


@api_view(['POST'])
@permission_classes([AllowAny])
def submit_feedback(request):
    try:
        res = requests.post(f'{FEEDBACK_SERVICE}/feedbacks/', json=request.data, timeout=5)
        return Response(res.json(), status=res.status_code)
    except Exception as e:
        return Response({'error': str(e)}, status=500)


@api_view(['GET', 'POST'])
@permission_classes([AllowAny])
def availability_templates(request):
    try:
        if request.method == 'GET':
            res = requests.get(
                f'{SCHEDULING_SERVICE}/availability-templates/',
                params=request.query_params,
                timeout=5,
            )
            return Response(res.json(), status=res.status_code)

        res = requests.post(f'{SCHEDULING_SERVICE}/availability-templates/', json=request.data, timeout=5)
        return Response(res.json(), status=res.status_code)
    except Exception as e:
        return Response({'error': str(e)}, status=500)


@api_view(['GET'])
@permission_classes([AllowAny])
def list_orders(request):
    try:
        res = requests.get(f'{FUNDING_SERVICE}/payments/', params=request.query_params, timeout=5)
        return Response(res.json(), status=res.status_code)
    except Exception as e:
        return Response({'error': str(e)}, status=500)

