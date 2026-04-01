# Copilot Instructions

## Project Context
This repository is a microservices architecture with BFF + gateway and event-driven integration.

## Required Checks For Backend Changes
1. Endpoint contract impact checked and documented.
2. Idempotency assessed for each write endpoint.
3. Outbox event added/updated for cross-service side effects.
4. Saga metadata propagated where relevant.
5. Migration files included for data model changes.

## Resilience Placement
- Circuit breaker should be implemented in caller side for outbound HTTP.
- In this codebase, primary caller layer is BFF.

## Documentation Obligations
- Update service README endpoint list.
- Update docs/api-specs for externally consumed contracts.
