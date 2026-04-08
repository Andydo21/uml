# Analysis and Design — Business Process Automation Solution

> **Goal**: Analyze a specific business process and design a service-oriented automation solution (SOA/Microservices).
> Scope: 4–6 week assignment — focus on **one business process**, not an entire system.

**References:**
1. *Service-Oriented Architecture: Analysis and Design for Services and Microservices* — Thomas Erl (2nd Edition)
2. *Microservices Patterns: With Examples in Java* — Chris Richardson
3. *Bài tập — Phát triển phần mềm hướng dịch vụ* — Hung Dang (available in Vietnamese)

---

## Part 1 — Analysis Preparation

### 1.1 Business Process Definition

Describe or diagram the high-level Business Process to be automated.

- **Domain**: Startup Ecosystem Management (Startup-Investor Pitching)
- **Business Process**: End-to-end Pitch Booking and Session Coordination (request slot -> reserve slot -> create meeting -> notify participants)
- **Actors**: Founder, Investor, Administrator, System Services (Booking, Scheduling, Meeting, Notification)
- **Scope**: Includes startup profile readiness, pitch slot booking, slot confirmation, meeting room auto-creation, and real-time notifications; excludes payment processing, legal contract signing, and offline post-deal due diligence.

**Process Diagram:**

```mermaid
flowchart TD
    A[Founder submits pitch booking request] --> B[Booking Service creates booking INITIALIZED]
    B --> C[Publish event pitch_booking_initiated]
    C --> D[Scheduling Service reserves available slot]
    D --> E[Publish event slot_confirmed]
    E --> F[Meeting Service creates meeting room]
    F --> G[Publish event meeting_auto_created]
    G --> H[Booking Service updates booking to CONFIRMED]
    H --> I[Notification Service sends real-time updates to Founder and Investor]
```

### 1.2 Existing Automation Systems

List existing systems, databases, or legacy logic related to this process.

| System Name | Type | Current Role | Interaction Method |
|-------------|------|--------------|-------------------|
| APISIX Gateway | API Gateway | Single entry point, routing requests to BFF/services | REST over HTTP |
| Web BFF | Backend-for-Frontend | Aggregates user-facing APIs for booking flow | REST over HTTP |
| Admin BFF | Backend-for-Frontend | Supports admin actions affecting startup/user state | REST over HTTP |
| Booking Service | Task Service | Orchestrates booking lifecycle and saga state | REST + Kafka events |
| Scheduling Service | Entity Service | Manages slot availability and reservations | REST + Kafka events |
| Meeting Service | Entity Service | Auto-creates meeting sessions after slot confirmation | Kafka events + REST |
| Notification Service | Utility Service | Delivers booking/meeting status updates in real time | Kafka events + WebSocket |
| PostgreSQL | Database | Persistent storage for service-owned data | SQL over internal network |
| Kafka | Message Broker | Event-driven choreography for booking saga | Topic-based pub/sub |
| Redis | Cache/PubSub | Caching and lightweight real-time support | Redis protocol |

> If none exist, state: *"None — the process is currently performed manually."*

### 1.3 Non-Functional Requirements

Non-functional requirements serve as input for identifying Utility Service and Microservice Candidates in step 2.7.

| Requirement    | Description |
|----------------|-------------|
| Performance    | Booking request APIs should target sub-200ms average response for synchronous calls under normal load; asynchronous status propagation should complete within a few seconds end-to-end. |
| Security       | Enforce authenticated access for founder/investor/admin actions, role-based authorization, and protected internal service communication via gateway-controlled routing. |
| Scalability    | Services must scale horizontally by role/domain (especially Booking, Notification, and BFF layers) to support growth in concurrent users and peak event traffic. |
| Availability   | Core booking workflow should remain highly available with resilient event processing and service health checks; target 99.9% uptime for user-facing APIs. |

---

## Part 2 — REST/Microservices Modeling

### 2.1 Decompose Business Process & 2.2 Filter Unsuitable Actions

Decompose the process from 1.1 into granular actions. Mark actions unsuitable for service encapsulation.

| # | Action | Actor | Description | Suitable? |
|---|--------|-------|-------------|-----------|
| 1 | Submit pitch booking request | Founder | Founder initiates booking for a pitch session | ✅ |
| 2 | Create booking record | Booking Service | Initialize booking with INITIALIZED state | ✅ |
| 3 | Publish pitch_booking_initiated event | Booking Service | Trigger downstream services via event | ✅ |
| 4 | Query available slots | Scheduling Service | Check slot availability within requested time range | ✅ |
| 5 | Reserve slot | Scheduling Service | Atomically reserve an available slot for the booking | ✅ |
| 6 | Publish slot_confirmed event | Scheduling Service | Notify other services of confirmed slot | ✅ |
| 7 | Auto-create meeting room | Meeting Service | Provision meeting/call infrastructure | ✅ |
| 8 | Publish meeting_auto_created event | Meeting Service | Broadcast meeting details to subscribers | ✅ |
| 9 | Update booking to CONFIRMED | Booking Service | Finalize booking record after all prerequisites met | ✅ |
| 10 | Send real-time notifications | Notification Service | Push notifications to Founder and Investor | ✅ |
| 11 | Approve/reject booking (admin review) | Administrator | Manual review and approval/rejection of booking | ❌ |

> Actions marked ❌: manual-only, require human judgment, or cannot be encapsulated as a service.

### 2.3 Entity Service Candidates

Identify business entities and group reusable (agnostic) actions into Entity Service Candidates.

| Entity | Service Candidate | Agnostic Actions |
|--------|-------------------|------------------|
| Booking | Booking Service | CreateBooking, ReadBooking, UpdateBooking, ListBookings, ChangeBookingStatus |
| Slot | Scheduling Service | QueryAvailableSlots, ReserveSlot, ReleaseSlot, CheckSlotAvailability |
| Meeting | Meeting Service | CreateMeeting, GetMeetingDetails, EndMeeting, UpdateMeetingParticipants |
| Notification | Notification Service | SendNotification, GetNotificationHistory, MarkNotificationAsRead |

### 2.4 Task Service Candidate

Group process-specific (non-agnostic) actions into a Task Service Candidate.

| Non-agnostic Action | Task Service Candidate |
|---------------------|------------------------|
| Orchestrate pitch booking saga (request → reserve → create meeting → confirm) | Booking Service (Task/Orchestrator) |
| Manage booking state machine (INITIALIZED → SLOT_RESERVED → MEETING_CREATED → CONFIRMED) | Booking Service (Task/Orchestrator) |
| Handle booking failure scenarios (slot unavailable, meeting creation failed) | Booking Service (Task/Orchestrator) |
| Choreograph multi-service coordination via event publishing | Booking Service (Task/Orchestrator) |

### 2.5 Identify Resources

Map entities/processes to REST URI Resources.

| Entity / Process | Resource URI |
|------------------|--------------|
| Booking | `/bookings`, `/bookings/{id}`, `/bookings/{id}/status` |
| Booking Events | `/bookings/{id}/events` |
| Slot | `/slots`, `/slots/{id}`, `/slots?date={date}&time_start={start}&time_end={end}` |
| Slot Reservation | `/slots/{id}/reserve`, `/slots/{id}/release` |
| Meeting | `/meetings`, `/meetings/{id}`, `/meetings/{id}/participants` |
| Notification | `/notifications`, `/notifications/{id}`, `/notifications?recipient={user_id}` |

### 2.6 Associate Capabilities with Resources and Methods

| Service Candidate | Capability | Resource | HTTP Method |
|-------------------|------------|----------|-------------|
| Booking Service | RequestPitchBooking | `/bookings` | POST |
| Booking Service | GetBookingDetails | `/bookings/{id}` | GET |
| Booking Service | ListBookings | `/bookings` | GET |
| Booking Service | UpdateBookingStatus | `/bookings/{id}/status` | PATCH |
| Booking Service | CancelBooking | `/bookings/{id}` | DELETE |
| Scheduling Service | QueryAvailableSlots | `/slots` | GET |
| Scheduling Service | ReserveSlot | `/slots/{id}/reserve` | POST |
| Scheduling Service | ReleaseSlot | `/slots/{id}/release` | POST |
| Meeting Service | CreateMeeting | `/meetings` | POST |
| Meeting Service | GetMeetingDetails | `/meetings/{id}` | GET |
| Meeting Service | UpdateMeetingParticipants | `/meetings/{id}/participants` | PATCH |
| Notification Service | SendNotification | `/notifications` | POST |
| Notification Service | GetNotificationHistory | `/notifications` | GET |
| Notification Service | MarkAsRead | `/notifications/{id}` | PATCH |

### 2.7 Utility Service & Microservice Candidates

Based on Non-Functional Requirements (1.3) and Processing Requirements, identify cross-cutting utility logic or logic requiring high autonomy/performance.

| Candidate | Type (Utility / Microservice) | Justification |
|-----------|-------------------------------|---------------|
| Notification Service | Utility | Cross-cutting responsibility for real-time status updates across multiple entities. Requires high availability (99.9% SLA) and horizontal scalability per NFR (1.3). Uses WebSocket + Kafka for decoupled async delivery. |
| API Gateway (APISIX) | Microservice | Entry point for all external client requests; handles authentication, rate limiting, request routing. Critical for security (1.3 requirement). |
| Booking Service | Microservice | Orchestrates multi-step booking saga; manages state transitionsand compensation logic. High autonomy required for consistency. |
| Scheduling Service | Microservice | Entity service managing domain logic for slot availability and reservation. Can scale independently based on slot query load. |
| Meeting Service | Microservice | Auto-provision meeting infrastructure; can scale independently from booking volume. May integrate with external meeting/video platforms. |

### 2.8 Service Composition Candidates

Interaction diagram showing how Service Candidates collaborate to fulfill the business process.

```mermaid
sequenceDiagram
    participant Founder as Founder (Web Client)
    participant Gateway as API Gateway
    participant BookingSvc as Booking Service
    participant SchedulingSvc as Scheduling Service
    participant MeetingSvc as Meeting Service
    participant NotificationSvc as Notification Service
    participant Kafka as Kafka (Event Bus)

    Founder->>Gateway: POST /bookings (request pitch slot)
    Gateway->>BookingSvc: Forward booking request
    BookingSvc->>BookingSvc: Create booking (INITIALIZED)
    BookingSvc->>Kafka: Publish pitch_booking_initiated
    BookingSvc-->>Gateway: 201 Created + booking_id
    Gateway-->>Founder: Booking confirmed (ref)

    Kafka->>SchedulingSvc: Consume pitch_booking_initiated
    SchedulingSvc->>SchedulingSvc: Query available slots
    SchedulingSvc->>SchedulingSvc: Reserve slot
    SchedulingSvc->>Kafka: Publish slot_confirmed
    
    Kafka->>MeetingSvc: Consume slot_confirmed
    MeetingSvc->>MeetingSvc: Create meeting room
    MeetingSvc->>Kafka: Publish meeting_auto_created
    
    Kafka->>BookingSvc: Consume meeting_auto_created
    BookingSvc->>BookingSvc: Update booking → CONFIRMED
    BookingSvc->>Kafka: Publish booking_confirmed
    
    Kafka->>NotificationSvc: Consume booking_confirmed
    NotificationSvc->>NotificationSvc: Prepare notifications
    NotificationSvc->>Founder: WebSocket: Booking confirmed
    NotificationSvc->>Kafka: Publish notifications_sent
```

---

## Part 3 — Service-Oriented Design

### 3.1 Uniform Contract Design

Service Contract specification for each service. Full OpenAPI specs:
- [`docs/api-specs/service-a.yaml`](api-specs/service-a.yaml)
- [`docs/api-specs/service-b.yaml`](api-specs/service-b.yaml)

**Service A:**

| Endpoint | Method | Media Type | Response Codes |
|----------|--------|------------|----------------|
|          |        |            |                |

**Service B:**

| Endpoint | Method | Media Type | Response Codes |
|----------|--------|------------|----------------|
|          |        |            |                |

### 3.2 Service Logic Design

Internal processing flow for each service.

**Service A:**

```mermaid
flowchart TD
    A[Receive Request] --> B{Validate?}
    B -->|Valid| C[(Process / DB)]
    B -->|Invalid| D[Return 4xx Error]
    C --> E[Return Response]
```

**Service B:**

```mermaid
flowchart TD
    A[Receive Request] --> B{Validate?}
    B -->|Valid| C[(Process / DB)]
    B -->|Invalid| D[Return 4xx Error]
    C --> E[Return Response]
```
