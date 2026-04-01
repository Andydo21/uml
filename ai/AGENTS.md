# AGENTS

## Role
Defines expectations for AI coding agents working in this repository.

## Repository Constraints
1. Respect service boundaries and ownership.
2. Do not introduce direct service-to-service database coupling.
3. Preserve backward compatibility for public APIs unless change is requested.
4. Every state-changing feature must consider:
- idempotency
- transactional outbox
- saga event metadata

## Reliability Rules
- Add idempotency to externally retried write endpoints.
- Write outbox event in the same DB transaction as domain mutation.
- Propagate metadata keys: _saga_id, _correlation_id, _idempotency_key.
- Ensure consumers are duplicate-safe and retry-safe.

## Documentation Rules
- Update corresponding README/readme when endpoints or worker commands change.
- Update docs/api-specs if request/response contract changes.

## Quality Rules
- Keep changes minimal and focused.
- Add migration files for model/table changes.
- Validate no syntax errors after edits.
