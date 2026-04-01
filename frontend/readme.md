# frontend

## Purpose
Contains web client surfaces used by users and admins.

## Structure
- web/
- admin/

## Guidelines
- Use BFF/gateway routes, avoid direct service host coupling.
- Keep API base URL configurable via environment.
- Handle partial failure responses gracefully.
