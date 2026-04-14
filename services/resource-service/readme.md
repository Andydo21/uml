# resource-service

## Purpose
Manages event resources and reservation state transitions.

## Base Paths
- /resources/...
- /resource-reservations/...

## Endpoints
### Resources
- GET /resources/
- POST /resources/
- GET /resources/{id}/
- PUT/PATCH /resources/{id}/
- DELETE /resources/{id}/
- POST /resources/reserve/
- POST /resources/release/
- POST /resources/fulfill/
- POST /resources/update_stock/

### Reservations
- GET /resource-reservations/
- GET /resource-reservations/{id}/

### Health
- GET /health/

## Reliability Notes
- Idempotency middleware is enabled for write endpoints (Idempotency-Key).
- Outbox events are emitted for create/update/delete/reserve/release/fulfill/update_stock flows.
- Saga/correlation/idempotency metadata is propagated into outbox payload.

## Operations
- python manage.py migrate
- python manage.py runserver
- python manage.py run_outbox_processor
- python manage.py run_kafka_consumer

## Circuit Breaker Strategy
- Circuit breaker remains caller-side for synchronous inter-service HTTP paths.

## Tech Stack
- Python 3.11 + Django REST Framework
- PostgreSQL for persistence
- Kafka for asynchronous events (where applicable)
- Redis for caching/realtime where required

