# matchmaking-service

## Purpose
Tracks user interaction and produces recommendation sets.

## Base Paths
- /recommendations/...
- /interactions/...

## Endpoints
### Recommendations
- POST /recommendations/track/
- GET /recommendations/for_user/?user_id=<id>&limit=<n>
- GET /recommendations/popular/?limit=<n>

### Interactions
- GET /interactions/
- GET /interactions/{id}/

### Health
- GET /health/

## Reliability Notes
- Idempotency middleware is enabled for write endpoints (Idempotency-Key).
- Outbox emitted on interaction track operation.
- Saga/correlation/idempotency metadata is propagated into outbox payload.

## Operations
- python manage.py migrate
- python manage.py runserver
- python manage.py run_outbox_processor
- python manage.py run_kafka_consumer

## Circuit Breaker Strategy
- Circuit breaker is applied at caller side (BFF) where outbound HTTP orchestration occurs.

## Tech Stack
- Python 3.11 + Django REST Framework
- PostgreSQL for persistence
- Kafka for asynchronous events (where applicable)
- Redis for caching/realtime where required

