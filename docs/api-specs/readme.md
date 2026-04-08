# docs/api-specs

## Purpose
Stores OpenAPI 3.0 files describing exposed HTTP APIs for all microservices and BFFs.

## Files

| File | Service | Internal Port |
|------|---------|---------------|
| `booking-service.yaml` | Booking Service | 4009 |
| `scheduling-service.yaml` | Scheduling Service | 4008 |
| `meeting-service.yaml` | Meeting Service | 4010 |
| `notification-service.yaml` | Notification Service | 4007 |
| `user-service.yaml` | User Service | 4001 |
| `startup-service.yaml` | Startup Service | 4002 |
| `matchmaking-service.yaml` | Matchmaking Service | 4006 |
| `funding-service.yaml` | Funding Service | 4004 |
| `resource-service.yaml` | Resource Service | 4005 |
| `feedback-service.yaml` | Feedback Service | 4011 |
| `admin-bff.yaml` | Admin BFF | 3002 |
| `web-bff.yaml` | Web BFF | via APISIX Gateway |

## Required Sections Per Spec
- `info`: title, version, description
- `servers`: base URL with correct port
- `paths`: all endpoints with methods, parameters, responses
- `components/schemas`: request/response schemas
- Error responses: 400, 401, 403, 404, 500
- Auth/security definitions (where applicable)
