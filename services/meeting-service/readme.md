# meeting-service

## Purpose
Maintains meeting records associated with pitch flow.

## Base Paths
- /api/... and /... fallback

## Endpoints
### Health
- GET /api/health/

### Meetings
- GET /api/meetings/
- POST /api/meetings/
- GET /api/meetings/{id}/
- PUT/PATCH /api/meetings/{id}/
- DELETE /api/meetings/{id}/

## Reliability Notes
- Idempotency middleware is enabled for write endpoints (Idempotency-Key).
- CRUD APIs emit outbox events with saga metadata propagation.
- Kafka consumer uses a circuit breaker for outbound call to scheduling-service.

## Operations
- python manage.py migrate
- python manage.py runserver
- python manage.py run_outbox_processor
- python manage.py run_kafka_consumer

## Circuit Breaker Strategy
- In addition to BFF-level circuit breaker, this service has local breaker in meeting consumer for scheduling-service HTTP lookup.

## Tech Stack
- Python 3.11 + Django REST Framework
- PostgreSQL for persistence
- Kafka for asynchronous events (where applicable)
- Redis for caching/realtime where required

