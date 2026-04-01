# Prompt: New Service

Create a new Django microservice with production-oriented baseline.

## Required Output
1. Folder structure
2. Core code files
3. Migration files
4. Runtime commands

## Mandatory Components
- Dockerfile
- requirements.txt
- manage.py and service settings module
- health endpoint
- outbox model and run_outbox_processor command
- idempotency record model and replay behavior for writes
- kafka consumer skeleton if service participates in saga
- readme.md with endpoint table and operation guide

## Acceptance Criteria
- Service starts with runserver.
- Migrations run cleanly.
- No syntax errors.
