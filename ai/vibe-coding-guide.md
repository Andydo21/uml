# Vibe Coding Guide

## Implementation Style
- Prefer clear, explicit code over clever shortcuts.
- Keep business logic close to domain service, not in BFF.
- Keep endpoint behavior deterministic for retries.

## Django Service Practices
- Use transaction.atomic for write flows that emit outbox events.
- Keep serializers responsible for input/output validation shape.
- Keep view methods concise and auditable.

## Event-Driven Practices
- Publish domain events only through outbox processors.
- Keep event_type naming stable.
- Include correlation metadata for traceability.

## Failure Handling
- Return actionable error messages.
- Avoid broad silent exception swallowing.
- Keep retry paths idempotent.
