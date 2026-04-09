# System Architecture

> This document is completed after [Analysis and Design](analysis-and-design.md).
> Based on the Service Candidates and Non-Functional Requirements identified there, this architecture selects suitable patterns and deployment structure.

**References:**
1. *Service-Oriented Architecture: Analysis and Design for Services and Microservices* - Thomas Erl (2nd Edition)
2. *Microservices Patterns: With Examples in Java* - Chris Richardson
3. *Bai tap - Phat trien phan mem huong dich vu* - Hung Dang

---

## 1. Pattern Selection

Select patterns based on business/technical justifications from your analysis.

| Pattern | Selected? | Business/Technical Justification |
|---------|-----------|----------------------------------|
| API Gateway | Yes | Centralized routing, access control, and entrypoint simplification for many backend services. |
| Database per Service | Yes | Domain ownership is separated by service schema and service-level data responsibility. |
| Shared Database | No | Avoid tight coupling and cross-service schema dependencies at business logic layer. |
| Saga | No | Current scope uses synchronous REST orchestration and endpoint-level transaction boundaries. |
| Event-driven / Message Queue | No | Current assignment scope prioritizes simpler synchronous implementation and observability. |
| CQRS | No | Read/write complexity is not high enough to justify model separation in this phase. |
| Circuit Breaker | Yes | Needed at caller side for outbound HTTP resilience and timeout isolation. |
| Service Registry / Discovery | No | Docker Compose DNS-based service naming is sufficient for current deployment scope. |
| Other: BFF (Backend for Frontend) | Yes | Separate web and admin APIs to keep client-specific concerns isolated. |

> Reference: *Microservices Patterns* - Chris Richardson, chapters on decomposition, data management, and communication patterns.

---

## 2. System Components

| Component | Responsibility | Tech Stack | Port |
|-----------|----------------|------------|------|
| Frontend | User interface for founder/investor/admin | Frontend service + static assets | 80 (via gateway route) |
| Gateway | Ingress routing and API proxy | Apache APISIX | 80, 9180 |
| Web BFF | Public API composition for founder/investor flows | Django REST Framework | 3001 |
| Admin BFF | Admin API composition and moderation flows | Django REST Framework | 3002 |
| User Service | Authentication and user profile management | Django + PostgreSQL | 4001 |
| Startup Service | Startup/investor profile lifecycle | Django + PostgreSQL | 4002 |
| Funding Service | Payment record management | Django + PostgreSQL | 4004 |
| Resource Service | Resource and reservation management | Django + PostgreSQL | 4005 |
| Matchmaking Service | Recommendation and interaction management | Django + PostgreSQL | 4006 |
| Notification Service | Notification send/list/read and realtime delivery | Django + PostgreSQL | 4007 |
| Scheduling Service | Availability templates and pitch slot management | Django + PostgreSQL | 4008 |
| Booking Service | Pitch request, booking, waitlist orchestration | Django + PostgreSQL | 4009 |
| Meeting Service | Meeting creation and participant management | Django + PostgreSQL | 4010 |
| Feedback Service | Feedback and investment interest management | Django + PostgreSQL | 4011 |
| Database | Persistent storage | PostgreSQL | 5432 |

---

## 3. Communication

### Inter-service Communication Matrix

| From -> To | Gateway | Web BFF | Admin BFF | User | Startup | Booking | Scheduling | Meeting | Notification | Feedback | Matchmaking | Resource | Funding | Database |
|------------|---------|---------|-----------|------|---------|---------|------------|---------|--------------|----------|-------------|----------|---------|----------|
| Frontend | HTTP | - | - | - | - | - | - | - | WebSocket/HTTP | - | - | - | - | - |
| Gateway | - | HTTP | HTTP | HTTP | HTTP | HTTP | HTTP | HTTP | HTTP | HTTP | HTTP | HTTP | HTTP | - |
| Web BFF | - | - | - | HTTP | HTTP | HTTP | HTTP | HTTP | HTTP | HTTP | HTTP | HTTP | HTTP | - |
| Admin BFF | - | - | - | HTTP | HTTP | HTTP | HTTP | HTTP | HTTP | - | - | - | - | - |
| Booking Service | - | - | - | HTTP | HTTP | - | HTTP | HTTP | HTTP | - | - | - | - | SQL |
| Scheduling Service | - | - | - | - | - | HTTP | - | - | - | - | - | - | - | SQL |
| Meeting Service | - | - | - | - | - | HTTP | HTTP | - | HTTP | - | - | HTTP | HTTP | SQL |
| Notification Service | - | - | - | - | - | - | - | - | - | - | - | - | - | SQL |
| Feedback Service | - | - | - | HTTP | - | - | - | HTTP | HTTP | - | HTTP | - | - | SQL |
| Matchmaking Service | - | - | - | HTTP | - | - | - | - | - | - | - | - | - | SQL |
| Resource Service | - | - | - | - | - | - | - | - | - | - | - | - | - | SQL |
| Funding Service | - | - | - | HTTP | - | - | - | - | - | - | - | - | - | SQL |

**Communication Notes:**
- External clients always enter through API Gateway.
- BFF layer is the primary caller for service APIs.
- Core business flow (booking -> scheduling -> meeting -> notification) uses synchronous REST calls.
- All services expose health endpoint `GET /health`.

---

## 4. Architecture Diagram

> Place diagrams in `docs/asset/` and reference here.

```mermaid
graph LR
    U[User] --> FE[Frontend]
    FE --> GW[API Gateway - APISIX]

    GW --> WBFF[Web BFF]
    GW --> ABFF[Admin BFF]

    WBFF --> USER[User Service]
    WBFF --> STARTUP[Startup Service]
    WBFF --> BOOK[Booking Service]
    WBFF --> SCHED[Scheduling Service]
    WBFF --> MEET[Meeting Service]
    WBFF --> NOTI[Notification Service]
    WBFF --> FEED[Feedback Service]
    WBFF --> MATCH[Matchmaking Service]
    WBFF --> RES[Resource Service]
    WBFF --> FUND[Funding Service]

    ABFF --> USER
    ABFF --> STARTUP
    ABFF --> BOOK
    ABFF --> SCHED
    ABFF --> MEET

    USER --> DB[(PostgreSQL)]
    STARTUP --> DB
    BOOK --> DB
    SCHED --> DB
    MEET --> DB
    NOTI --> DB
    FEED --> DB
    MATCH --> DB
    RES --> DB
    FUND --> DB
```

---

## 5. Deployment

- All services are containerized with Docker.
- Services are orchestrated via Docker Compose.
- Internal communication uses Docker Compose DNS service names.
- API Gateway routes external traffic to BFF/services.
- Single startup command:

```bash
docker compose up --build
```
