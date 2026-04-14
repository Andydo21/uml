# booking-service

## Purpose
Owns pitch-request and pitch-booking lifecycle.

## Base Paths
- /api/... from booking_service/urls.py
- /... fallback include for compatibility

## Endpoints
### Health
- GET /api/health/

### Pitch Requests
- GET /api/pitch-requests/
- POST /api/pitch-requests/
- GET /api/pitch-requests/{id}/
- PUT/PATCH /api/pitch-requests/{id}/
- DELETE /api/pitch-requests/{id}/
- POST /api/pitch-requests/{id}/approve/
- POST /api/pitch-requests/{id}/reject/

### Pitch Bookings
- GET /api/pitch-bookings/
- POST /api/pitch-bookings/
- GET /api/pitch-bookings/{id}/
- PUT/PATCH /api/pitch-bookings/{id}/
- DELETE /api/pitch-bookings/{id}/
- POST /api/pitch-bookings/{id}/cancel/

### Waitlists
- GET /api/waitlists/
- POST /api/waitlists/
- GET /api/waitlists/{id}/
- PUT/PATCH /api/waitlists/{id}/
- DELETE /api/waitlists/{id}/

### Booking History
- GET /api/pitch-booking-history/
- GET /api/pitch-booking-history/{id}/

## Reliability Notes
- Idempotency implemented for key write flows with BookingIdempotencyRecord.
- Outbox table: booking_outbox_events.
- Saga metadata attached to outbox payload when headers exist.

## Operations
- python manage.py migrate
- python manage.py runserver 0.0.0.0:4009
- python manage.py run_outbox_processor
- python manage.py run_kafka_consumer

## Tech Stack
- Python 3.11 + Django REST Framework
- PostgreSQL for persistence
- Kafka for asynchronous events (where applicable)
- Redis for caching/realtime where required

