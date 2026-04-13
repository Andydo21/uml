# Services

## Overview
This folder contains all backend domain microservices. Each service is independently deployable and owns its own data model.

Default runtime in docker-compose.yml is reduced to the core process:
- user-service
- booking-service
- scheduling-service
- meeting-service

## Services
- booking-service: pitch request and booking orchestration
- feedback-service: reviews and investment-interest records
- funding-service: payment lifecycle
- matchmaking-service: recommendation and interaction tracking
- meeting-service: meeting records
- notification-service: notification delivery and read-state
- resource-service: resource stock and reservation lifecycle
- scheduling-service: investor availability and pitch slots
- startup-service: startup and investor business profiles
- user-service: auth and user account management

## Cross-Cutting Reliability Rules
1. Idempotency
- Idempotency-Key is now supported across services.
- Booking/Funding/Notification use persisted idempotency records.
- Remaining services use idempotency middleware-based replay protection.

2. Transactional Outbox
- Event rows must be written in the same DB transaction as state changes.
- Outbox processors publish asynchronously to Kafka.

3. Saga Metadata
- Preserve and propagate _saga_id, _correlation_id, _idempotency_key in event payloads.
- Consumer handlers must be safe for retries and duplicates.

4. Circuit Breaker
- Implement circuit breaker at caller side for outbound HTTP.
- In this repository, BFF layer is primary location for synchronous cross-service HTTP calls.
- Domain services should add caller-side breaker only if they start direct HTTP orchestration.
- Meeting service consumer also includes local breaker for scheduling-service HTTP lookup.

## Standard Runtime Checklist Per Service
1. Install dependencies
2. Apply migrations
3. Start API process
4. Start run_outbox_processor worker if present
5. Start run_kafka_consumer worker if present
