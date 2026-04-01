# BFF

## Purpose
Backend-for-Frontend layer that shields clients from service topology complexity.

## Components
- web-bff: user-facing aggregation APIs
- admin-bff: admin aggregation and moderation APIs

## Why Circuit Breaker Is Here
- BFF makes synchronous outbound HTTP calls to many services.
- Circuit breaker belongs to caller-side resilience, so BFF is correct placement.
- Prevents cascading failures and reduces tail-latency amplification.
