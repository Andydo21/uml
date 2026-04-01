# admin-bff

## Purpose
Provides admin-facing APIs that aggregate data across services.

## Key Responsibilities
- Dashboard aggregation
- Moderation and management actions
- Role gate checks using gateway headers

## Resilience
- Timeout on upstream calls
- Circuit breaker on outbound HTTP requests
- Graceful degradation for partial data retrieval
