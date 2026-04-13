# System Architecture

> This document is completed **after** [Analysis and Design](analysis-and-design-pitch.md).
> Based on the Service Candidates and Non-Functional Requirements identified there, select appropriate architecture patterns and design the deployment architecture.

**References:**
1. *Service-Oriented Architecture: Analysis and Design for Services and Microservices* — Thomas Erl (2nd Edition)
2. *Microservices Patterns: With Examples in Java* — Chris Richardson
3. *Bài tập — Phát triển phần mềm hướng dịch vụ* — Hung Dang (available in Vietnamese)

---

## 1. Pattern Selection

Select patterns based on business/technical justifications from your analysis.

| Pattern | Selected? | Business/Technical Justification |
|---------|-----------|----------------------------------|
| API Gateway | ✅ Yes | Centralized ingress routing, authentication header injection, and single entrypoint for all clients (Frontend → BFF → Services). Implemented with **Apache APISIX**. |
| BFF (Backend-For-Frontend) | ✅ Yes | A dedicated **Web BFF** layer aggregates and proxies calls from the browser client to downstream microservices, and enforces role-based access control using the JWT role claim. |
| Database per Service | ✅ Yes | Each service owns its own schema (tables) within a shared PostgreSQL instance, maintaining domain data isolation and preventing cross-service schema coupling. |
| Shared Database | ⚠️ Partial | While logical ownership is per-service, all services share one PostgreSQL instance for simplicity in the current deployment scope. Schema separation enforces bounded-context boundaries. |
| Saga (Choreography) | ✅ Yes | The pitch booking flow spans three services (Booking → Scheduling → Meeting). A **Choreography-based Saga** via Kafka coordinates the distributed transaction and triggers compensating transactions automatically when any step fails. |
| Event-driven / Message Queue | ✅ Yes | **Apache Kafka** is used as the message broker for all inter-service Saga events on the `pitching_events` topic. Each service has a dedicated consumer group and a Transactional Outbox to guarantee reliable event delivery. |
| CQRS | ❌ No | Read/write complexity is not high enough to justify separate read and write models in this phase. |
| Circuit Breaker | ✅ Yes | The **Web BFF** wraps all outgoing HTTP calls with a per-host circuit breaker (threshold: 3 failures, recovery: 20 s). The **Meeting Service** Kafka consumer also applies a circuit breaker when calling Scheduling Service for slot timing data, with a fallback to prevent consumer thread blockage. |
| Idempotency | ✅ Yes | The **Booking, Scheduling, and Meeting Services** store every mutating request by its `Idempotency-Key` header in dedicated `IdempotencyRecord` tables. On duplicate requests (same key, same payload hash), the original response is replayed. This allows clients to safely retry without triggering duplicate Side-Effects. |
| Service Registry / Discovery | ❌ No | Docker Compose DNS-based service naming (`user-service`, `booking-service`, etc.) is sufficient for the current deployment scope. |

> Reference: *Microservices Patterns* — Chris Richardson, chapters on decomposition, data management, and communication patterns.

---

## 2. System Components

| Component | Responsibility | Tech Stack | Port |
|-----------|----------------|------------|------|
| **Frontend** | User interface for Startup / Investor / Admin roles | HTML + JavaScript | 80 (via Gateway route) |
| **API Gateway** | Ingress routing, JWT verification, rate limiting | Apache APISIX | 80, 9180 |
| **Web BFF** | API composition, role-based access control, circuit breaker | Django REST Framework | dynamic (via Gateway) |
| **User Service** | Authentication, JWT issuance, user profile management | Django + PostgreSQL | 4001 |
| **Booking Service** | Pitch request lifecycle, booking orchestration, Saga initiator | Django + PostgreSQL + Kafka | 4009 |
| **Scheduling Service** | Availability templates, pitch slot management, slot locking | Django + PostgreSQL + Kafka | 4008 |
| **Meeting Service** | Auto-create virtual meeting rooms (Zoom) on booking confirmation | Django + PostgreSQL + Kafka | 4010 |
| **Database** | Persistent storage shared across all services (schema-isolated) | PostgreSQL | 5432 |
| **Message Broker** | Asynchronous event bus for Saga coordination | Apache Kafka + Zookeeper | 9092 |

---

## 3. Communication

### Inter-service Communication Matrix

| From → To | Gateway | Web BFF | User Service | Booking Service | Scheduling Service | Meeting Service | Database | Kafka |
|-----------|---------|---------|--------------|-----------------|-------------------|-----------------|----------|-------|
| **Frontend** | HTTP | — | — | — | — | — | — | — |
| **Gateway** | — | HTTP | — | — | — | — | — | — |
| **Web BFF** | — | — | HTTP | HTTP | HTTP | HTTP | — | — |
| **Booking Service** | — | — | — | — | — | — | SQL | Publish |
| **Scheduling Service** | — | — | — | — | — | — | SQL | Publish / Consume |
| **Meeting Service** | — | — | — | — | HTTP | — | SQL | Publish / Consume |

**Communication Notes:**
- External clients always enter through the **API Gateway**.
- The **Web BFF** is the primary caller for all service APIs; downstream services do not call each other directly via HTTP except where noted.
- The **Meeting Service** calls **Scheduling Service** directly via HTTP to fetch slot timing data when auto-creating a meeting.
- The core booking Saga flow (`pitch_booking_initiated` → `slot_confirmed` → `meeting_auto_created`) is fully **asynchronous via Kafka**.
- All services expose a health endpoint: `GET /health/`.

---

## 4. Architecture Diagram

```mermaid
graph LR
    U([User / Browser]) --> FE[Frontend]
    FE --> GW[API Gateway\nAPISIX :80]

    GW --> BFF[Web BFF\nCircuit Breaker]

    BFF --> US[User Service\n:4001]
    BFF --> BS[Booking Service\n:4009]
    BFF --> SS[Scheduling Service\n:4008]
    BFF --> MS[Meeting Service\n:4010]

    US --> DB[(PostgreSQL\n:5432)]
    BS --> DB
    SS --> DB
    MS --> DB

    BS -->|Publish events| K[[Kafka\npitching_events]]
    SS -->|Publish & Consume| K
    MS -->|Publish & Consume| K

    MS -->|GET slot time| SS
```

---

## 5. Deployment

- All services are containerized with **Docker**.
- Services are orchestrated via **Docker Compose**.
- Internal communication uses Docker Compose DNS service names (e.g., `user-service`, `kafka`).
- **Apache APISIX** routes external traffic to the Web BFF and Frontend.
- Single startup command:

```bash
docker compose up --build
```
