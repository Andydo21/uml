# funding-service

## Purpose
Handles payment creation, processing simulation, refund, and stats.

## Base Paths
- /payments/... from funding_app router

## Endpoints
### Payments CRUD
- GET /payments/
- POST /payments/
- GET /payments/{id}/
- PUT/PATCH /payments/{id}/
- DELETE /payments/{id}/

### Custom Actions
- POST /payments/process/
- POST /payments/{id}/refund/
- GET /payments/stats/

### Health
- GET /health/

## Reliability Notes
- Idempotency implemented with FundingIdempotencyRecord.
- Outbox table: funding_outbox_events.
- Saga metadata propagated into emitted events.

## Operations
- python manage.py migrate
- python manage.py runserver 0.0.0.0:4004
- python manage.py run_outbox_processor
- python manage.py run_kafka_consumer

## Tech Stack
- Python 3.11 + Django REST Framework
- PostgreSQL for persistence
- Kafka for asynchronous events (where applicable)
- Redis for caching/realtime where required

