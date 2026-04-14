# feedback-service

## Purpose
Stores post-pitch feedback and investor investment-interest signals.

## Base Paths
- /api/... and /... fallback

## Endpoints
### Health
- GET /api/health/

### Feedbacks
- GET /api/feedbacks/
- POST /api/feedbacks/
- GET /api/feedbacks/{id}/
- PUT/PATCH /api/feedbacks/{id}/
- DELETE /api/feedbacks/{id}/

### Investment Interests
- GET /api/investment-interests/
- POST /api/investment-interests/
- GET /api/investment-interests/{id}/
- PUT/PATCH /api/investment-interests/{id}/
- DELETE /api/investment-interests/{id}/

## Reliability Notes
- Idempotency middleware is enabled for write endpoints (Idempotency-Key).
- Outbox events are emitted on create in both aggregate roots.
- Saga/correlation/idempotency metadata is propagated into outbox payload.

## Operations
- python manage.py migrate
- python manage.py runserver 0.0.0.0:4011
- python manage.py run_outbox_processor
- python manage.py run_kafka_consumer

## Circuit Breaker Strategy
- Circuit breaker is implemented at caller side (BFF) for synchronous inter-service HTTP.

## Tech Stack
- Python 3.11 + Django REST Framework
- PostgreSQL for persistence
- Kafka for asynchronous events (where applicable)
- Redis for caching/realtime where required

