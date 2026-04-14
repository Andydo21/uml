# startup-service

## Purpose
Manages startup and investor profiles and moderation actions.

## Base Paths
- /startups/...
- /investors/...

## Endpoints
### Health
- GET /health/

### Startups
- GET /startups/
- POST /startups/
- GET /startups/{id}/
- PUT/PATCH /startups/{id}/
- DELETE /startups/{id}/
- GET /startups/{id}/reviews/
- GET /startups/{id}/reviews/summary/
- GET /startups/stats/
- POST /startups/{id}/approve/
- POST /startups/{id}/reject/

### Investors
- GET /investors/
- POST /investors/
- GET /investors/{id}/
- PUT/PATCH /investors/{id}/
- DELETE /investors/{id}/

## Reliability Notes
- Idempotency middleware is enabled for write endpoints (Idempotency-Key).
- Outbox events emitted for create/update/delete/approve/reject startup actions.
- Saga/correlation/idempotency metadata is propagated into outbox payload.

## Operations
- python manage.py migrate
- python manage.py runserver
- python manage.py run_outbox_processor
- python manage.py run_kafka_consumer

## Tech Stack
- Python 3.11 + Django REST Framework
- PostgreSQL for persistence
- Kafka for asynchronous events (where applicable)
- Redis for caching/realtime where required

