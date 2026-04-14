# notification-service

## Purpose
Creates notifications, exposes read/list APIs, and pushes real-time updates via channels.

## Base Path
- /api/notifications/...

## Endpoints
- GET /api/notifications/health/
- POST /api/notifications/send/
- GET /api/notifications/list/?user_id=<id>
- PUT /api/notifications/{id}/read/

## Reliability Notes
- Idempotency implemented with NotificationIdempotencyRecord.
- Outbox table: notification_outbox_events.
- Outbox worker publishes notification events.
- Consumer forwards saga completion event welcome_email_sent with metadata propagation.

## Runtime Dependencies
- Redis for channels layer
- Kafka for event consume/publish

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

