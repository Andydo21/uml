# Analysis and Design — Business Process Automation Solution (TRUE)

> Goal: Analyze one business process and design a service-oriented automation solution.
> Assignment scope: 4-6 weeks, focus on one process only.

**References:**
1. Service-Oriented Architecture: Analysis and Design for Services and Microservices - Thomas Erl (2nd Edition)
2. Microservices Patterns: With Examples in Java - Chris Richardson
3. Bai tap - Phat trien phan mem huong dich vu - Hung Dang

---

## Part 1 — Analysis Preparation

### 1.1 Business Process Definition

Describe or diagram the high-level Business Process to be automated.

- **Domain**: Startup Ecosystem Management
- **Business Process**: Pitch Booking and Session Coordination for Startup-Investor Matching
- **Actors**: Founder, Investor, Administrator, System
- **Scope**: Includes user registration/login, startup profile management, pitch request lifecycle, slot scheduling, meeting creation, notifications, post-meeting feedback, recommendation tracking, resource reservation, and optional funding request. Excludes legal contract signing and external payment gateway settlement details.

**Process Diagram:**

```mermaid
flowchart TD
    A[Founder register/login] --> B[Founder creates or updates startup profile]
    B --> C[Founder submits pitch request]
    C --> D[System checks available pitch slots]
    D -->|Available| E[Reserve slot]
    D -->|No slot| E1[Move request to waitlist]
    E --> F[Create meeting]
    F --> G[Admin reviews pitch request]
    G -->|Approve| H[Booking status CONFIRMED]
    G -->|Reject| I[Booking status REJECTED]
    H --> J[Send notifications]
    J --> K[Collect feedback and investment interest]
    K --> L[Update recommendations and follow-up resources/funding]
```

### 1.2 Existing Automation Systems

List existing systems, databases, or legacy logic related to this process.

| System Name | Type | Current Role | Interaction Method |
|-------------|------|--------------|-------------------|
| Web BFF | Application service | Public-facing unified API for founders/investors | HTTP/REST |
| Admin BFF | Application service | Admin operations for startup/pitch/user moderation | HTTP/REST |
| API Gateway (APISIX) | Gateway | Routing, ingress, central entrypoint | HTTP reverse proxy |
| User Service | Entity service | Register/login and user profile lifecycle | HTTP/REST + Kafka events |
| Startup Service | Entity service | Startup and investor profile management | HTTP/REST + Kafka events |
| Booking Service | Task + entity service | Pitch request, booking, waitlist lifecycle | HTTP/REST + Kafka choreography |
| Scheduling Service | Entity service | Availability templates and pitch slots | HTTP/REST + Kafka events |
| Meeting Service | Entity service | Meeting creation and participant handling | HTTP/REST + Kafka events |
| Notification Service | Utility service | Notification send/list/read and event fanout | HTTP/REST + Kafka |
| Feedback Service | Entity service | Feedback and investment interest records | HTTP/REST |
| Matchmaking Service | Utility/microservice | Interaction tracking and recommendation generation | HTTP/REST |
| Resource Service | Entity service | Resource and reservation lifecycle | HTTP/REST |
| Funding Service | Entity service | Payment records for follow-up funding flow | HTTP/REST |
| PostgreSQL | Database | Persistent storage for all services | SQL |
| Kafka | Event broker | Saga choreography and asynchronous integration | Pub/Sub |

### 1.3 Non-Functional Requirements

Non-functional requirements serve as input for identifying Utility Service and Microservice Candidates in step 2.7.

| Requirement    | Description |
|----------------|-------------|
| Performance    | Main synchronous APIs should respond within 300ms average under normal load; heavy cross-service work should be asynchronous via Kafka. |
| Security       | Enforce authentication and role-based authorization at BFF/gateway, with auditability for state changes. |
| Scalability    | Services must scale independently by domain load (booking/scheduling/notification hotspots). |
| Availability   | Core booking flow should tolerate temporary internal failures through retries, idempotency, and eventual consistency. |

---

## Part 2 — REST/Microservices Modeling

### 2.1 Decompose Business Process & 2.2 Filter Unsuitable Actions

Decompose the process from 1.1 into granular actions. Mark actions unsuitable for service encapsulation.

| # | Action | Actor | Description | Suitable? |
|---|--------|-------|-------------|-----------|
| 1 | Register account | Founder / Investor | Create user identity | ✅ |
| 2 | Login | Founder / Investor / Admin | Authenticate and receive access context | ✅ |
| 3 | Create or update startup profile | Founder | Maintain startup data | ✅ |
| 4 | Submit pitch request | Founder | Open request to pitch with investors | ✅ |
| 5 | Review pitch request | Admin | Human judgment for approve/reject | ❌ |
| 6 | Query available slots | Founder / System | Find feasible time slots | ✅ |
| 7 | Reserve slot | System | Lock slot for selected pitch | ✅ |
| 8 | Create meeting | System | Create meeting record for confirmed slot | ✅ |
| 9 | Send booking notification | System | Notify founder and investor outcomes | ✅ |
| 10 | Submit post-meeting feedback | Investor | Store quality and outcome feedback | ✅ |
| 11 | Track interaction and generate recommendations | System | Feed recommendation logic | ✅ |
| 12 | Allocate resources and create funding/payment record | System / Admin | Post-pitch support activities | ✅ |

> Actions marked ❌: manual-only or requiring human judgment (admin decision itself). The system still encapsulates the final state update API.

### 2.3 Entity Service Candidates

Identify business entities and group reusable (agnostic) actions into Entity Service Candidates.

| Entity | Service Candidate | Agnostic Actions |
|--------|-------------------|------------------|
| User | User Service | Register, Login, List/Retrieve/Update/Delete user |
| Startup | Startup Service | Create, List/Retrieve, Update, Delete startup |
| Investor | Startup Service | Create, List/Retrieve, Update, Delete investor |
| PitchRequest | Booking Service | Create, List/Retrieve, Update, Delete pitch request |
| PitchBooking | Booking Service | Create, List/Retrieve, Update, Delete booking |
| Waitlist | Booking Service | Create, List/Retrieve, Update, Delete waitlist |
| BookingHistory | Booking Service | List/Retrieve history |
| AvailabilityTemplate | Scheduling Service | Create, List/Retrieve, Update, Delete template |
| PitchSlot | Scheduling Service | Create, List/Retrieve, Update, Delete, update status |
| Meeting | Meeting Service | Create, List/Retrieve, Update, Delete meeting |
| MeetingParticipant | Meeting Service | Add/remove meeting participants |
| Notification | Notification Service | Send, list by user, mark as read |
| Feedback | Feedback Service | Create, List/Retrieve, Update, Delete feedback |
| InvestmentInterest | Feedback Service | Create, List/Retrieve, Update, Delete investment interest |
| Resource | Resource Service | Create, List/Retrieve, Update, Delete resource |
| ResourceReservation | Resource Service | Create, List/Retrieve, Update, Delete reservation |
| Payment | Funding Service | Create, List/Retrieve, Update, Delete payment |
| Recommendation | Matchmaking Service | Create/List/Retrieve/Update/Delete recommendation |
| Interaction | Matchmaking Service | Create/List/Retrieve/Update/Delete interaction |

### 2.4 Task Service Candidate

Group process-specific (non-agnostic) actions into a Task Service Candidate.

| Non-agnostic Action | Task Service Candidate |
|---------------------|------------------------|
| Coordinate pitch request -> slot reservation -> meeting creation -> booking confirmation | Booking Service (PitchBookingCoordinator) |
| Handle startup approval and downstream role/notification propagation | Startup Service + User Service + Notification Service |
| Handle post-meeting loop (feedback + recommendation update) | Feedback Service + Matchmaking Service |
| Coordinate support workflow after confirmation (resource/funding follow-up) | Resource Service + Funding Service |

### 2.5 Identify Resources

Map entities/processes to REST URI Resources.

| Entity / Process | Resource URI |
|------------------|--------------|
| User/Auth | `/register`, `/login`, `/users`, `/users/{id}` |
| Startup | `/startups`, `/startups/{id}` |
| Investor | `/investors`, `/investors/{id}` |
| Pitch Request | `/pitch-requests`, `/pitch-requests/{id}` |
| Pitch Booking | `/pitch-bookings`, `/pitch-bookings/{id}` |
| Waitlist | `/waitlists`, `/waitlists/{id}` |
| Booking History | `/pitch-booking-history`, `/pitch-booking-history/{id}` |
| Availability Template | `/availability-templates`, `/availability-templates/{id}`, `/availability-templates/by_investor` |
| Pitch Slot | `/pitch-slots`, `/pitch-slots/{id}`, `/pitch-slots/{id}/update_status`, `/pitch-slots/stats` |
| Meeting | `/meetings`, `/meetings/{id}`, `/meetings/{id}/participants` |
| Notification | `/send`, `/list`, `/{pk}/read` |
| Feedback | `/feedbacks`, `/feedbacks/{id}` |
| Investment Interest | `/investment-interests`, `/investment-interests/{id}` |
| Payment | `/payments`, `/payments/{id}` |
| Resource | `/resources`, `/resources/{id}` |
| Resource Reservation | `/resource-reservations`, `/resource-reservations/{id}` |
| Recommendation | `/recommendations`, `/recommendations/{id}` |
| Interaction | `/interactions`, `/interactions/{id}` |

### 2.6 Associate Capabilities with Resources and Methods

| Service Candidate | Capability | Resource | HTTP Method |
|-------------------|------------|----------|-------------|
| User Service | Register account | `/register` | POST |
| User Service | Login | `/login` | POST |
| User Service | User CRUD | `/users`, `/users/{id}` | GET, POST, PUT, DELETE |
| Startup Service | Startup CRUD | `/startups`, `/startups/{id}` | GET, POST, PUT, DELETE |
| Startup Service | Investor CRUD | `/investors`, `/investors/{id}` | GET, POST, PUT, DELETE |
| Booking Service | Pitch request CRUD | `/pitch-requests`, `/pitch-requests/{id}` | GET, POST, PUT, DELETE |
| Booking Service | Pitch booking CRUD | `/pitch-bookings`, `/pitch-bookings/{id}` | GET, POST, PUT, DELETE |
| Booking Service | Waitlist CRUD | `/waitlists`, `/waitlists/{id}` | GET, POST, PUT, DELETE |
| Scheduling Service | Availability template CRUD | `/availability-templates`, `/availability-templates/{id}` | GET, POST, PUT, DELETE |
| Scheduling Service | Get templates by investor | `/availability-templates/by_investor` | GET |
| Scheduling Service | Pitch slot CRUD | `/pitch-slots`, `/pitch-slots/{id}` | GET, POST, PUT, DELETE |
| Scheduling Service | Update slot status | `/pitch-slots/{id}/update_status` | PATCH |
| Meeting Service | Meeting CRUD | `/meetings`, `/meetings/{id}` | GET, POST, PUT, DELETE |
| Meeting Service | Participant management | `/meetings/{id}/participants` | PATCH |
| Notification Service | Send notification | `/send` | POST |
| Notification Service | List notifications | `/list` | GET |
| Notification Service | Mark notification read | `/{pk}/read` | PATCH |
| Feedback Service | Feedback CRUD | `/feedbacks`, `/feedbacks/{id}` | GET, POST, PUT, DELETE |
| Feedback Service | Investment interest CRUD | `/investment-interests`, `/investment-interests/{id}` | GET, POST, PUT, DELETE |
| Matchmaking Service | Recommendation CRUD | `/recommendations`, `/recommendations/{id}` | GET, POST, PUT, DELETE |
| Matchmaking Service | Interaction CRUD | `/interactions`, `/interactions/{id}` | GET, POST, PUT, DELETE |
| Resource Service | Resource CRUD | `/resources`, `/resources/{id}` | GET, POST, PUT, DELETE |
| Resource Service | Reservation CRUD | `/resource-reservations`, `/resource-reservations/{id}` | GET, POST, PUT, DELETE |
| Funding Service | Payment CRUD | `/payments`, `/payments/{id}` | GET, POST, PUT, DELETE |

### 2.7 Utility Service & Microservice Candidates

Based on Non-Functional Requirements (1.3) and Processing Requirements, identify cross-cutting utility logic or logic requiring high autonomy/performance.

| Candidate | Type (Utility / Microservice) | Justification |
|-----------|-------------------------------|---------------|
| Notification Service | Utility + Microservice | Cross-cutting concern for all business outcomes; should scale independently for high fanout and real-time updates. |
| Matchmaking Service | Microservice | Recommendation logic is compute-heavy and domain-specific, suitable for independent scaling and evolution. |
| Booking Service | Task Microservice | Core process coordinator with state transitions and saga orchestration/choreography responsibilities. |
| Scheduling Service | Microservice | Slot allocation has contention and consistency requirements, needs autonomy for high write concurrency. |
| Funding Service | Microservice | Financial records require separate lifecycle, stricter audit/security controls, and idempotent writes. |
| Resource Service | Microservice | Physical/virtual resource reservation has separate throughput and business policies from core booking. |

### 2.8 Service Composition Candidates

Interaction diagram showing how Service Candidates collaborate to fulfill the business process.

```mermaid
sequenceDiagram
    participant Founder
    participant WebBFF
    participant BookingService
    participant SchedulingService
    participant MeetingService
    participant NotificationService
    participant FeedbackService
    participant MatchmakingService

    Founder->>WebBFF: Submit pitch request
    WebBFF->>BookingService: POST /pitch-requests
    BookingService->>SchedulingService: Reserve pitch slot
    SchedulingService-->>BookingService: Slot confirmed
    BookingService->>MeetingService: POST /meetings
    MeetingService-->>BookingService: Meeting created
    BookingService->>NotificationService: Publish booking result
    NotificationService-->>Founder: Real-time notification
    Founder->>WebBFF: Submit feedback after meeting
    WebBFF->>FeedbackService: POST /feedbacks
    FeedbackService->>MatchmakingService: Track interaction/update recommendations
```

---

## Part 3 — Service-Oriented Design

### 3.1 Uniform Contract Design

Service Contract specification for each service. Full OpenAPI specs:
- [docs/api-specs/user-service.yaml](api-specs/user-service.yaml)
- [docs/api-specs/startup-service.yaml](api-specs/startup-service.yaml)
- [docs/api-specs/booking-service.yaml](api-specs/booking-service.yaml)
- [docs/api-specs/scheduling-service.yaml](api-specs/scheduling-service.yaml)
- [docs/api-specs/meeting-service.yaml](api-specs/meeting-service.yaml)
- [docs/api-specs/notification-service.yaml](api-specs/notification-service.yaml)
- [docs/api-specs/feedback-service.yaml](api-specs/feedback-service.yaml)
- [docs/api-specs/matchmaking-service.yaml](api-specs/matchmaking-service.yaml)
- [docs/api-specs/resource-service.yaml](api-specs/resource-service.yaml)
- [docs/api-specs/funding-service.yaml](api-specs/funding-service.yaml)
- [docs/api-specs/web-bff.yaml](api-specs/web-bff.yaml)
- [docs/api-specs/admin-bff.yaml](api-specs/admin-bff.yaml)

**Core Process Contracts (Booking + Scheduling + Meeting + Notification):**

| Endpoint | Method | Media Type | Response Codes |
|----------|--------|------------|----------------|
| `/pitch-requests` | GET, POST | `application/json` | 200, 201, 400 |
| `/pitch-requests/{id}` | GET, PUT, DELETE | `application/json` | 200, 204, 404 |
| `/pitch-bookings` | GET, POST | `application/json` | 200, 201 |
| `/pitch-bookings/{id}` | GET, PUT, DELETE | `application/json` | 200, 204, 404 |
| `/availability-templates` | GET, POST | `application/json` | 200, 201 |
| `/pitch-slots` | GET, POST | `application/json` | 200, 201 |
| `/pitch-slots/{id}/update_status` | PATCH | `application/json` | 200, 400, 404 |
| `/meetings` | GET, POST | `application/json` | 200, 201 |
| `/meetings/{id}/participants` | PATCH | `application/json` | 200, 400, 404 |
| `/send` | POST | `application/json` | 200, 400 |
| `/list` | GET | `application/json` | 200 |
| `/{pk}/read` | PATCH | `application/json` | 200, 404 |

**Supporting Contracts (User + Startup + Feedback + Matchmaking + Resource + Funding):**

| Endpoint Group | Method | Media Type | Response Codes |
|----------------|--------|------------|----------------|
| `/register`, `/login` | POST | `application/json` | 200, 201, 400, 401 |
| `/users`, `/users/{id}` | GET, POST, PUT, DELETE | `application/json` | 200, 201, 204, 404 |
| `/startups`, `/startups/{id}` | GET, POST, PUT, DELETE | `application/json` | 200, 201, 204, 404 |
| `/investors`, `/investors/{id}` | GET, POST, PUT, DELETE | `application/json` | 200, 201, 204, 404 |
| `/feedbacks`, `/feedbacks/{id}` | GET, POST, PUT, DELETE | `application/json` | 200, 201, 204, 404 |
| `/investment-interests`, `/investment-interests/{id}` | GET, POST, PUT, DELETE | `application/json` | 200, 201, 204, 404 |
| `/recommendations`, `/recommendations/{id}` | GET, POST, PUT, DELETE | `application/json` | 200, 201, 204, 404 |
| `/interactions`, `/interactions/{id}` | GET, POST, PUT, DELETE | `application/json` | 200, 201, 204, 404 |
| `/resources`, `/resources/{id}` | GET, POST, PUT, DELETE | `application/json` | 200, 201, 204, 404 |
| `/resource-reservations`, `/resource-reservations/{id}` | GET, POST, PUT, DELETE | `application/json` | 200, 201, 204, 404 |
| `/payments`, `/payments/{id}` | GET, POST, PUT, DELETE | `application/json` | 200, 201, 204, 404 |

### 3.2 Service Logic Design

Internal processing flow for each service.

**Web BFF (Client-facing Composition):**

```mermaid
flowchart TD
    A[Receive request from Founder or Investor] --> B{Authenticated?}
    B -->|No| C[Return 401]
    B -->|Yes| D[Validate input and route by use case]
    D --> E[Call target domain service]
    E --> F[Normalize response for frontend]
    F --> G[Return JSON response]
```

**Admin BFF (Admin Composition):**

```mermaid
flowchart TD
    A[Receive admin action request] --> B{Admin role valid?}
    B -->|No| C[Return 403]
    B -->|Yes| D[Forward to Startup or Booking or User service]
    D --> E[Aggregate status for dashboard]
    E --> F[Return admin response]
```

**User Service:**

```mermaid
flowchart TD
    A[Receive register or login or user CRUD] --> B{Payload valid?}
    B -->|No| C[Return 4xx]
    B -->|Yes| D[Create or verify account in DB]
    D --> E[Return user profile or auth result]
```

**Startup Service:**

```mermaid
flowchart TD
    A[Receive startup or investor profile request] --> B{Payload and ownership valid?}
    B -->|No| C[Return 4xx or 403]
    B -->|Yes| D[Write or read startup and investor data]
    D --> E[Return profile state]
```

**Booking Service (Task Coordinator):**

```mermaid
flowchart TD
    A[Receive pitch request] --> B{Validate request and user context}
    B -->|Invalid| C[Return 4xx error]
    B -->|Valid| D[Create PitchRequest and initial Booking]
    D --> E[Call Scheduling Service or trigger slot workflow]
    E -->|No slot| F[Create or update Waitlist state]
    E -->|Slot confirmed| G[Call Meeting Service create meeting]
    G --> H[Update Booking status]
    H --> I[Publish event for Notification]
    I --> J[Return success response]
```

**Scheduling Service:**

```mermaid
flowchart TD
    A[Receive slot or availability request] --> B{Template or slot valid?}
    B -->|No| C[Return 4xx]
    B -->|Yes| D[Create or update availability and slots]
    D --> E{Booking flow?}
    E -->|Yes| F[Update slot status to RESERVED]
    E -->|No| G[Keep slot AVAILABLE]
    F --> H[Return slot state]
    G --> H
```

**Meeting Service:**

```mermaid
flowchart TD
    A[Receive meeting create or update request] --> B{Slot and participants valid?}
    B -->|No| C[Return 4xx]
    B -->|Yes| D[Create or update meeting record]
    D --> E[Return meeting details]
```

**Notification Service (Utility Event Handler):**

```mermaid
flowchart TD
    A[Receive event or API /send] --> B{Payload valid?}
    B -->|Invalid| C[Return 4xx]
    B -->|Valid| D[Create notification record]
    D --> E[Push realtime message]
    E --> F[Expose list/read APIs]
    F --> G[Return success]
```

**Feedback Service:**

```mermaid
flowchart TD
    A[Receive feedback or investment interest] --> B{Payload valid?}
    B -->|No| C[Return 4xx]
    B -->|Yes| D[Store feedback or interest]
    D --> E[Return created resource]
```

**Matchmaking Service:**

```mermaid
flowchart TD
    A[Receive interaction tracking or recommendation query] --> B{Input valid?}
    B -->|No| C[Return 4xx]
    B -->|Yes| D[Update interaction data]
    D --> E[Compute or fetch recommendations]
    E --> F[Return recommendation list]
```

**Resource Service:**

```mermaid
flowchart TD
    A[Receive resource or reservation request] --> B{Resource available?}
    B -->|No| C[Return conflict or 404]
    B -->|Yes| D[Create or update reservation]
    D --> E[Return reservation state]
```

**Funding Service:**

```mermaid
flowchart TD
    A[Receive payment create or update request] --> B{Payment payload valid?}
    B -->|No| C[Return 4xx]
    B -->|Yes| D[Store payment record]
    D --> E[Return payment status]
```

**Cross-service End-to-End Execution (Summary):**

```mermaid
flowchart LR
    U[User Service] --> S[Startup Service]
    S --> B[Booking Service]
    B --> SC[Scheduling Service]
    SC --> M[Meeting Service]
    M --> N[Notification Service]
    N --> F[Feedback Service]
    F --> MM[Matchmaking Service]
    M --> R[Resource Service]
    M --> FU[Funding Service]
```
