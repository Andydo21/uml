# gateway

## Purpose
Ingress layer that routes external requests into BFF/service topology.

## Responsibilities
- Routing and path forwarding
- Security boundary and auth header propagation
- TLS/certificate support for local development assets

## Notes
- Keep routing rules aligned with BFF/service URL contracts.
- Any change in public endpoint path should be reflected in docs/api-specs.
