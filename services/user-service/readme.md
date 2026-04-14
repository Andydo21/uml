# user-service

## Purpose
Handles user registration/login and user profile CRUD.

## Base Paths
- /...

## Endpoints
### Health
- GET /health/

### Auth
- POST /register/
- POST /login/

### Users
- GET /users/
- POST /users/
- GET /users/{id}/
- PUT/PATCH /users/{id}/
- DELETE /users/{id}/
- GET /users/stats/

## Reliability Notes
- Idempotency middleware is enabled for write endpoints (Idempotency-Key).
- Outbox events: user_created, user_updated, user_deleted.
- Saga/correlation/idempotency metadata is propagated into outbox payload.

## Operations
- python manage.py migrate
- python manage.py runserver 0.0.0.0:4001
- python manage.py run_outbox_processor
- python manage.py run_kafka_consumer

## Tech Stack
- Python 3.11 + Django REST Framework
- PostgreSQL for persistence
- Kafka for asynchronous events (where applicable)
- Redis for caching/realtime where required

