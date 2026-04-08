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

<<<<<<< HEAD
### 1.3 Non-Functional Requirements

=======
> If none exist, state: *"None — the process is currently performed manually."*

### 1.3 Non-Functional Requirements

Non-functional requirements serve as input for identifying Utility Service and Microservice Candidates in step 2.7.

>>>>>>> origin/main
| Requirement    | Description |
|----------------|-------------|
| Performance    | Booking request APIs should target sub-200ms average response for synchronous calls under normal load; asynchronous status propagation should complete within a few seconds end-to-end. |
| Security       | Enforce authenticated access for founder/investor/admin actions, role-based authorization, and protected internal service communication via gateway-controlled routing. |
| Scalability    | Services must scale horizontally by role/domain (especially Booking, Notification, and BFF layers) to support growth in concurrent users and peak event traffic. |
| Availability   | Core booking workflow should remain highly available with resilient event processing and service health checks; target 99.9% uptime for user-facing APIs. |

---

## Part 2 — REST/Microservices Modeling

### 2.1 Decompose Business Process & 2.2 Filter Unsuitable Actions

<<<<<<< HEAD
=======
Decompose the process from 1.1 into granular actions. Mark actions unsuitable for service encapsulation.

>>>>>>> origin/main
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

<<<<<<< HEAD
### 2.3 Entity Service Candidates

=======
> Actions marked ❌: manual-only, require human judgment, or cannot be encapsulated as a service.

### 2.3 Entity Service Candidates

Identify business entities and group reusable (agnostic) actions into Entity Service Candidates.

>>>>>>> origin/main
| Entity | Service Candidate | Agnostic Actions |
|--------|-------------------|------------------|
| Booking | Booking Service | CreateBooking, ReadBooking, UpdateBooking, ListBookings, ChangeBookingStatus |
| Slot | Scheduling Service | QueryAvailableSlots, ReserveSlot, ReleaseSlot, CheckSlotAvailability |
| Meeting | Meeting Service | CreateMeeting, GetMeetingDetails, EndMeeting, UpdateMeetingParticipants |
| Notification | Notification Service | SendNotification, GetNotificationHistory, MarkNotificationAsRead |
<<<<<<< HEAD
| User | User Service | AuthenticateUser, CreateUser, UpdateProfile, GetUserRole |
| Startup | Startup Service | CreateStartupProfile, GetStartupDetails, CreateInvestorProfile |
| Funding | Funding Service | ProcessPayment, GetPaymentStatus |
| Matchmaking | Matchmaking Service | GenerateRecommendations, TrackInteractions |
| Resource | Resource Service | ManageResources, ReserveResource |
| Feedback | Feedback Service | SubmitFeedback, SubmitInvestmentInterest |

### 2.4 Task Service Candidate

=======

### 2.4 Task Service Candidate

Group process-specific (non-agnostic) actions into a Task Service Candidate.

>>>>>>> origin/main
| Non-agnostic Action | Task Service Candidate |
|---------------------|------------------------|
| Orchestrate pitch booking saga (request → reserve → create meeting → confirm) | Booking Service (Task/Orchestrator) |
| Manage booking state machine (INITIALIZED → SLOT_RESERVED → MEETING_CREATED → CONFIRMED) | Booking Service (Task/Orchestrator) |
| Handle booking failure scenarios (slot unavailable, meeting creation failed) | Booking Service (Task/Orchestrator) |
| Choreograph multi-service coordination via event publishing | Booking Service (Task/Orchestrator) |

### 2.5 Identify Resources

<<<<<<< HEAD
| Entity / Process | Resource URI |
|------------------|--------------|
| Booking | `/bookings`, `/bookings/{id}`, `/bookings/{id}/status` |
| Slot | `/slots`, `/slots/{id}/reserve`, `/slots/{id}/release` |
| Meeting | `/meetings`, `/meetings/{id}`, `/meetings/{id}/participants` |
| Notification | `/notifications`, `/notifications/{id}`, `/notifications?recipient={user_id}` |
| User | `/users`, `/users/{id}`, `/register`, `/login` |
| Admin Actions | `/admin/bookings/{id}/approve`, `/admin/bookings/{id}/reject` |
| Startup / Investor | `/startups`, `/startups/{id}`, `/investors`, `/investors/{id}` |
| Payment | `/payments`, `/payments/{id}` |
| Matchmaking | `/recommendations`, `/interactions` |
| Resource | `/resources`, `/resource-reservations` |
| Feedback | `/feedbacks`, `/investment-interests` |
=======
Map entities/processes to REST URI Resources.

| Entity / Process | Resource URI |
|------------------|--------------|
| Booking | `/bookings`, `/bookings/{id}`, `/bookings/{id}/status` |
| Booking Events | `/bookings/{id}/events` |
| Slot | `/slots`, `/slots/{id}`, `/slots?date={date}&time_start={start}&time_end={end}` |
| Slot Reservation | `/slots/{id}/reserve`, `/slots/{id}/release` |
| Meeting | `/meetings`, `/meetings/{id}`, `/meetings/{id}/participants` |
| Notification | `/notifications`, `/notifications/{id}`, `/notifications?recipient={user_id}` |
>>>>>>> origin/main

### 2.6 Associate Capabilities with Resources and Methods

| Service Candidate | Capability | Resource | HTTP Method |
|-------------------|------------|----------|-------------|
| Booking Service | RequestPitchBooking | `/bookings` | POST |
| Booking Service | GetBookingDetails | `/bookings/{id}` | GET |
<<<<<<< HEAD
| Scheduling Service | ReserveSlot | `/slots/{id}/reserve` | POST |
| Meeting Service | CreateMeeting | `/meetings` | POST |
| Notification Service | SendNotification | `/notifications` | POST |
| User Service | RegisterUser | `/register` | POST |
| Startup Service | CreateStartup | `/startups` | POST |
| Funding Service | CreatePayment | `/payments` | POST |
| Matchmaking Service | ListRecommendations | `/recommendations` | GET |
| Resource Service | CreateResource | `/resources` | POST |
| Feedback Service | SubmitFeedback | `/feedbacks` | POST |
| Admin BFF | ApproveBooking | `/admin/bookings/{id}/approve` | POST |

### 2.7 Utility Service & Microservice Candidates

| Candidate | Type (Utility / Microservice) | Justification |
|-----------|-------------------------------|---------------|
| Notification Service | Utility | Cross-cutting real-time delivery. High availability (99.9%). WebSocket + Kafka. |
| API Gateway (APISIX) | Microservice | Single entry point, auth, routing, security. |
| Booking Service | Microservice | Orchestrates multi-step saga; handles state transitions and compensation. |
| User Service | Microservice | Entity service for identity, profiles, and roles. Scales with login load. |
| Startup Service | Microservice | Manages entity states for startups and investors. Profile discovery. |
| Funding Service | Microservice | Secure financial transactions. High consistency requirements. |
| Matchmaking Service | Microservice | AI/ML compute-intensive recommendation engine. |
| Admin BFF | Microservice | Aggregates internal APIs for Admin Dashboard workflows. |

### 2.8 Service Composition Candidates

=======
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

>>>>>>> origin/main
```mermaid
sequenceDiagram
    participant Founder as Founder (Web Client)
    participant Gateway as API Gateway
<<<<<<< HEAD
    participant UserSvc as User Service
    participant Matchmaking as Matchmaking Svc
    participant StartupSvc as Startup Service
    participant BookingSvc as Booking Service
    participant AdminBFF as Admin BFF
    participant FundingSvc as Funding Service
    participant SchedulingSvc as Scheduling Service
    participant ResourceSvc as Resource Service
    participant MeetingSvc as Meeting Service
    participant NotificationSvc as Notification Service
    participant FeedbackSvc as Feedback Service
    participant Kafka as Kafka (Event Bus)

    %% Pre-Booking: Auth & Discovery
    Founder->>Gateway: POST /login
    Gateway->>UserSvc: Validate credentials
    UserSvc-->>Gateway: Issued Auth Token
    Founder->>Gateway: GET /recommendations
    Gateway->>Matchmaking: Forward request
    Matchmaking-->>Founder: Return Investor Recommendations

    %% Original Booking Flow Starts
    Founder->>Gateway: POST /bookings (request pitch slot)
    Gateway->>BookingSvc: Forward booking request
    
    %% Injection: Check Profile Readiness
    BookingSvc->>StartupSvc: GET /startups/{id}
    StartupSvc-->>BookingSvc: 200 OK (Profile Ready)
    
=======
    participant BookingSvc as Booking Service
    participant SchedulingSvc as Scheduling Service
    participant MeetingSvc as Meeting Service
    participant NotificationSvc as Notification Service
    participant Kafka as Kafka (Event Bus)

    Founder->>Gateway: POST /bookings (request pitch slot)
    Gateway->>BookingSvc: Forward booking request
>>>>>>> origin/main
    BookingSvc->>BookingSvc: Create booking (INITIALIZED)
    BookingSvc->>Kafka: Publish pitch_booking_initiated
    BookingSvc-->>Gateway: 201 Created + booking_id
    Gateway-->>Founder: Booking confirmed (ref)

<<<<<<< HEAD
    %% Injection: Admin Approval & Payment
    par Admin Approval
        Kafka->>AdminBFF: Consume pitch_booking_initiated
        AdminBFF->>BookingSvc: Approve booking metadata
    and Funding Processing
        Kafka->>FundingSvc: Consume pitch_booking_initiated
        FundingSvc->>FundingSvc: Process slot transaction
    end

    %% Original Scheduling Flow
=======
>>>>>>> origin/main
    Kafka->>SchedulingSvc: Consume pitch_booking_initiated
    SchedulingSvc->>SchedulingSvc: Query available slots
    SchedulingSvc->>SchedulingSvc: Reserve slot
    SchedulingSvc->>Kafka: Publish slot_confirmed
    
<<<<<<< HEAD
    %% Injection: Resource Reservation
    Kafka->>ResourceSvc: Consume slot_confirmed
    ResourceSvc->>ResourceSvc: Reserve physical event resource
    
    %% Original Meeting Flow
=======
>>>>>>> origin/main
    Kafka->>MeetingSvc: Consume slot_confirmed
    MeetingSvc->>MeetingSvc: Create meeting room
    MeetingSvc->>Kafka: Publish meeting_auto_created
    
<<<<<<< HEAD
    %% Original Booking Finalization
=======
>>>>>>> origin/main
    Kafka->>BookingSvc: Consume meeting_auto_created
    BookingSvc->>BookingSvc: Update booking → CONFIRMED
    BookingSvc->>Kafka: Publish booking_confirmed
    
<<<<<<< HEAD
    %% Original Notification Flow
=======
>>>>>>> origin/main
    Kafka->>NotificationSvc: Consume booking_confirmed
    NotificationSvc->>NotificationSvc: Prepare notifications
    NotificationSvc->>Founder: WebSocket: Booking confirmed
    NotificationSvc->>Kafka: Publish notifications_sent
<<<<<<< HEAD

    %% Post-Pitch Flow
    Note over Founder, FeedbackSvc: After Meeting Concludes
    Founder->>Gateway: POST /feedbacks
    Gateway->>FeedbackSvc: Store text feedback
    FeedbackSvc->>Matchmaking: Update ML interaction weights
=======
>>>>>>> origin/main
```

---

## Part 3 — Service-Oriented Design

### 3.1 Uniform Contract Design

Service Contract specification for each service. Full OpenAPI specs:
<<<<<<< HEAD
- [`docs/api-specs/booking-service.yaml`](api-specs/booking-service.yaml)
- [`docs/api-specs/scheduling-service.yaml`](api-specs/scheduling-service.yaml)
- [`docs/api-specs/meeting-service.yaml`](api-specs/meeting-service.yaml)
- [`docs/api-specs/notification-service.yaml`](api-specs/notification-service.yaml)
- [`docs/api-specs/user-service.yaml`](api-specs/user-service.yaml)
- [`docs/api-specs/startup-service.yaml`](api-specs/startup-service.yaml)
- [`docs/api-specs/matchmaking-service.yaml`](api-specs/matchmaking-service.yaml)
- [`docs/api-specs/funding-service.yaml`](api-specs/funding-service.yaml)
- [`docs/api-specs/resource-service.yaml`](api-specs/resource-service.yaml)
- [`docs/api-specs/feedback-service.yaml`](api-specs/feedback-service.yaml)
- [`docs/api-specs/admin-bff.yaml`](api-specs/admin-bff.yaml)
- [`docs/api-specs/web-bff.yaml`](api-specs/web-bff.yaml)

**Booking Service:**

| Endpoint | Method | Media Type | Response Codes |
|----------|--------|------------|----------------|
| `/pitch-requests` | GET, POST | `application/json` | 200 OK / 201 Created |
| `/pitch-requests/{id}` | GET, PUT, DELETE | `application/json` | 200 OK / 204 No Content |
| `/pitch-bookings` | GET, POST | `application/json` | 200 OK / 201 Created |
| `/pitch-bookings/{id}` | GET, PUT, DELETE | `application/json` | 200 OK / 204 No Content |
| `/waitlists` | GET, POST | `application/json` | 200 OK / 201 Created |
| `/waitlists/{id}` | GET, DELETE | `application/json` | 200 OK / 204 No Content |
| `/pitch-booking-history` | GET | `application/json` | 200 OK |
| `/pitch-booking-history/{id}` | GET | `application/json` | 200 OK |

**Scheduling Service:**

| Endpoint | Method | Media Type | Response Codes |
|----------|--------|------------|----------------|
| `/availability-templates` | GET, POST | `application/json` | 200 OK / 201 Created |
| `/availability-templates/{id}` | GET, PUT, DELETE | `application/json` | 200 OK / 204 No Content |
| `/availability-templates/by_investor` | GET | `application/json` | 200 OK |
| `/pitch-slots` | GET, POST | `application/json` | 200 OK / 201 Created |
| `/pitch-slots/{id}` | GET, PUT, DELETE | `application/json` | 200 OK / 204 No Content |
| `/pitch-slots/{id}/update_status` | PATCH | `application/json` | 200 OK |
| `/pitch-slots/stats` | GET | `application/json` | 200 OK |

**User Service:**

| Endpoint | Method | Media Type | Response Codes |
|----------|--------|------------|----------------|
| `/login` | POST | `application/json` | 200 OK |
| `/register` | POST | `application/json` | 201 Created |
| `/users` | GET, POST | `application/json` | 200 OK / 201 Created |
| `/users/{id}` | GET, PUT, DELETE | `application/json` | 200 OK / 204 No Content |

**Meeting Service:**

| Endpoint | Method | Media Type | Response Codes |
|----------|--------|------------|----------------|
| `/meetings` | GET, POST | `application/json` | 200 OK / 201 Created |
| `/meetings/{id}` | GET, PUT, DELETE | `application/json` | 200 OK / 204 No Content |

**Notification Service:**

| Endpoint | Method | Media Type | Response Codes |
|----------|--------|------------|----------------|
| `/send` | POST | `application/json` | 200 OK |
| `/list` | GET | `application/json` | 200 OK |
| `/{pk}/read` | PATCH | `application/json` | 200 OK |

**Startup Service:**

| Endpoint | Method | Media Type | Response Codes |
|----------|--------|------------|----------------|
| `/startups` | GET, POST | `application/json` | 200 OK / 201 Created |
| `/startups/{id}` | GET, PUT, DELETE | `application/json` | 200 OK / 204 No Content |
| `/investors` | GET, POST | `application/json` | 200 OK / 201 Created |
| `/investors/{id}` | GET, PUT, DELETE | `application/json` | 200 OK / 204 No Content |

**Matchmaking Service:**

| Endpoint | Method | Media Type | Response Codes |
|----------|--------|------------|----------------|
| `/recommendations` | GET, POST | `application/json` | 200 OK / 201 Created |
| `/recommendations/{id}` | GET | `application/json` | 200 OK |
| `/interactions` | GET, POST | `application/json` | 200 OK / 201 Created |
| `/interactions/{id}` | GET | `application/json` | 200 OK |

**Funding Service:**

| Endpoint | Method | Media Type | Response Codes |
|----------|--------|------------|----------------|
| `/payments` | GET, POST | `application/json` | 200 OK / 201 Created |
| `/payments/{id}` | GET, PUT | `application/json` | 200 OK |

**Resource Service:**

| Endpoint | Method | Media Type | Response Codes |
|----------|--------|------------|----------------|
| `/resources` | GET, POST | `application/json` | 200 OK / 201 Created |
| `/resources/{id}` | GET, PUT | `application/json` | 200 OK |
| `/resource-reservations` | GET, POST | `application/json` | 200 OK / 201 Created |
| `/resource-reservations/{id}` | GET | `application/json` | 200 OK |

**Feedback Service:**

| Endpoint | Method | Media Type | Response Codes |
|----------|--------|------------|----------------|
| `/feedbacks` | GET, POST | `application/json` | 200 OK / 201 Created |
| `/feedbacks/{id}` | GET | `application/json` | 200 OK |
| `/investment-interests` | GET, POST | `application/json` | 200 OK / 201 Created |
| `/investment-interests/{id}` | GET | `application/json` | 200 OK |

**Admin BFF:**

| Endpoint | Method | Media Type | Response Codes |
|----------|--------|------------|----------------|
| `/dashboard` | GET | `application/json` | 200 OK |
| `/startups` | GET | `application/json` | 200 OK |
| `/startups/{startup_id}` | GET | `application/json` | 200 OK |
| `/startups/{startup_id}/approve` | POST | `application/json` | 200 OK |
| `/startups/{startup_id}/reject` | POST | `application/json` | 200 OK |
| `/pitch-slots` | GET | `application/json` | 200 OK |
| `/pitch-slots/{slot_id}/status` | PATCH | `application/json` | 200 OK |
| `/pitch-requests` | GET | `application/json` | 200 OK |
| `/pitch-requests/{pitch_id}/approve` | POST | `application/json` | 200 OK |
| `/pitch-requests/{pitch_id}/reject` | POST | `application/json` | 200 OK |
| `/users` | GET | `application/json` | 200 OK |
| `/users/{user_id}` | GET | `application/json` | 200 OK |
| `/users/{user_id}/ban` | POST | `application/json` | 200 OK |
| `/users/{user_id}/block` | POST | `application/json` | 200 OK |
| `/users/{user_id}/unblock` | POST | `application/json` | 200 OK |

**Web BFF:**

| Endpoint | Method | Media Type | Response Codes |
|----------|--------|------------|----------------|
| `/home` | GET | `application/json` | 200 OK |
| `/users/login` | POST | `application/json` | 200 OK |
| `/users/register` | POST | `application/json` | 201 Created |
| `/startups/{startup_id}` | GET | `application/json` | 200 OK |
| `/startups/{startup_id}/approve` | POST | `application/json` | 200 OK |
| `/startups/{startup_id}/reject` | POST | `application/json` | 200 OK |
| `/investor/profile` | GET | `application/json` | 200 OK |
| `/pitch/submit` | POST | `application/json` | 201 Created |
| `/pitch/list` | GET | `application/json` | 200 OK |
| `/pitch/{request_id}/approve` | POST | `application/json` | 200 OK |
| `/pitch/{request_id}/reject` | POST | `application/json` | 200 OK |
| `/slots` | GET | `application/json` | 200 OK |
| `/slots/{slot_id}/book` | POST | `application/json` | 200 OK |
| `/meetings` | GET | `application/json` | 200 OK |
| `/feedback/submit` | POST | `application/json` | 201 Created |
| `/feedbacks` | GET | `application/json` | 200 OK |

### 3.2 Service Logic Design

**Booking Service Logic:**

```mermaid
flowchart TD
    A[Receive Booking Request] --> B{Valid Payload?}
    B -->|No| C[Return 400 Bad Request]
    B -->|Yes| D{Startup Ready?}
    D -->|No| E[Return 403 Forbidden]
    D -->|Yes| F[(Save INITIALIZED state to DB)]
    F --> G[Publish pitch_booking_initiated]
    G --> H[Return 201 Created]
```

**Scheduling Service Logic:**

```mermaid
flowchart TD
    A[Consume pitch_booking_initiated event] --> B{Check Slot Availability}
    B -->|Unavailable| C[Publish slot_failed event]
    B -->|Available| D[(Atomically Update Slot to RESERVED in DB)]
    D --> E[Publish slot_confirmed event]
```

**User Service Logic:**

```mermaid
flowchart TD
    A[Receive Login Request] --> B{Validate Credentials}
    B -->|Invalid| C[Return 401 Unauthorized]
    B -->|Valid| D[Generate JWT Token]
    D --> E[Return 200 OK with Token]
```

**Meeting Service Logic:**

```mermaid
flowchart TD
    A[Consume slot_confirmed event] --> B[(Provision Virtual Meeting Room)]
    B --> C[Publish meeting_auto_created event]
```

**Notification Service Logic:**

```mermaid
flowchart TD
    A[Consume booking_confirmed event] --> B[Format Push Data]
    B --> C[Push WebSocket Alert to Client]
```

**Startup Service Logic:**

```mermaid
flowchart TD
    A[Receive Profile Check Request] --> B[(Fetch from Profile DB)]
    B -->|Not Found| C[Return 404 Not Found]
    B -->|Found| D[Return 200 OK data]
```

**Matchmaking Service Logic:**

```mermaid
flowchart TD
    A[Receive Match Request] --> B[Extract Matrix User Data]
    B --> C[Query ML Embedding Space]
    C --> D[Rank Recommended Investors]
    D --> E[Return 200 OK List]
```

**Funding Service Logic:**

```mermaid
flowchart TD
    A[Consume booking_approved event] --> B[(Lock Balance / Process Transaction)]
    B --> C[Publish payment_completed event]
```

**Resource Service Logic:**

```mermaid
flowchart TD
    A[Consume slot_confirmed event] --> B[(Check Physical Room Availability)]
    B --> C[(Reserve Room in DB)]
    C --> D[Log Allocation]
```

**Feedback Service Logic:**

```mermaid
flowchart TD
    A[Receive Feedback Submission] --> B[(Write to Feedback DB)]
    B --> C[Trigger Data Pipeline Event]
    C --> D[Return 201 Created]
```

**Admin BFF Logic:**

```mermaid
flowchart TD
    A[Receive Manual Approval] --> B[Format API Request to Booking Svc]
    B --> C[Forward to Booking Service API]
    C --> D[Return Response to Dashboard UI]
```
=======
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
>>>>>>> origin/main
