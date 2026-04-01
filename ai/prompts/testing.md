# Prompt: Testing

Create tests for a backend service change.

## Minimum Coverage
- Happy path response
- Validation error path
- Permission/auth behavior when applicable
- Idempotency replay and key-conflict behavior for writes
- Outbox row existence after successful state mutation
- Consumer-side duplicate safety if event handling changed

## Output
- Test file updates
- How to run test command
- Short summary of what is covered
