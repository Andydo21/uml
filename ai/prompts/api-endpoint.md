# Prompt: API Endpoint

Implement one endpoint in an existing service.

## Must Include
- Request validation and clear error responses
- Stable response schema
- Transaction boundaries for state mutation
- Outbox event if change affects other services
- Idempotency behavior for retry-prone writes

## Deliverables
1. Endpoint code change
2. Migration if model changes
3. Tests for success and failure
4. README update for endpoint list

## Reliability Checklist
- Duplicate request handling
- Conflict behavior for key reuse with different payload
- Saga metadata propagation when producing events
