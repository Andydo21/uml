# web-bff

## Purpose
Aggregates and proxies endpoints for web clients.

## Key Responsibilities
- Translate frontend payloads into service-specific requests
- Normalize response shape
- Apply resilience around upstream service calls

## Upstream Services (Current Scope)
- user-service
- booking-service
- scheduling-service
- meeting-service
- startup-service
- feedback-service
- funding-service

## Endpoints
- GET /health/
- GET /home/
- POST /users/login/
- POST /users/register/
- GET /startups/
- GET /startups/{startup_id}/
- GET/POST /startups/{startup_id}/reviews/
- GET /feedbacks/
- POST /feedback/submit/
- GET /orders/
- GET/POST /availability-templates/
- POST /pitch/submit/
- POST /pitch-requests/add/ (compat alias)
- GET /pitch/list/
- POST /pitch/{request_id}/approve/
- POST /pitch/{request_id}/reject/
- GET /slots/
- POST/PATCH /slots/{slot_id}/book/
- GET /meetings/

## Resilience
- Timeout per request
- Circuit breaker per upstream host
- Stable error response when upstream unavailable
