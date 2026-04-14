# admin-bff

## Purpose
Provides admin-facing APIs that aggregate data across services.

## Key Responsibilities
- Dashboard aggregation
- Moderation and management actions
- Role gate checks using gateway headers

## Upstream Services (Current Scope)
- user-service
- startup-service
- scheduling-service
- booking-service

## Endpoints
- GET /health/
- GET /dashboard/
- GET/POST /startups/
- PUT/DELETE /startups/{startup_id}/
- POST /startups/{startup_id}/approve/
- POST /startups/{startup_id}/reject/
- GET /pitch-slots/
- PUT/PATCH /pitch-slots/{slot_id}/status/
- GET /pitch-requests/
- POST /pitch-requests/{pitch_id}/approve/
- POST /pitch-requests/{pitch_id}/reject/
- GET /users/
- GET /users/{user_id}/
- PUT /users/{user_id}/ban/
- POST /users/{user_id}/block/
- POST /users/{user_id}/unblock/

## Resilience
- Timeout on upstream calls
- Circuit breaker on outbound HTTP requests
- Graceful degradation for partial data retrieval
