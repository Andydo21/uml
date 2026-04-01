# web-bff

## Purpose
Aggregates and proxies endpoints for web clients.

## Key Responsibilities
- Translate frontend payloads into service-specific requests
- Normalize response shape
- Apply resilience around upstream service calls

## Resilience
- Timeout per request
- Circuit breaker per upstream host
- Stable error response when upstream unavailable
