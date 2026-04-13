# Analysis and Design — Business Process Automation Solution (TRUE)

> Goal: Analyze one business process and design a service-oriented automation solution.
> Assignment scope: 4-6 weeks, focus on one process only.

**References:**
1. Service-Oriented Architecture: Analysis and Design for Services and Microservices - Thomas Erl (2nd Edition)
2. Microservices Patterns: With Examples in Java - Chris Richardson
3. Service-Oriented Software Development Exercise - Hung Dang

---

## Part 1 — Analysis Preparation

### 1.1 Business Process Definition

Describe or diagram the high-level Business Process to be automated.

- **Domain**: Startup Ecosystem / Investor Relations
- **Business Process**: Startup Pitch Booking and Meeting Scheduling Process
- **Actors**: Startup (Founder), Investor, Admin
- **Scope**:
    - **In scope**: submitting a pitch request, reviewing and approving or rejecting the request by an Admin or Investor, booking an available pitch slot, locking the slot to prevent double-booking, and automatically creating a virtual meeting room (Zoom) upon confirmation.
    - **Out of scope**: Room/slot searching and filtering UI, user profile management, payment processing, and matchmaking logic.

**Process Diagram:**

```mermaid
flowchart TD
    A([Startup registers & logs in]) --> B[Submit Pitch Request]
    B --> C{Admin / Investor Reviews}
    C -->|Rejected| D([End: Pitch Rejected])
    C -->|Approved| E[Browse Available Pitch Slots]
    E --> F[Book a Pitch Slot]
    F --> G{Slot Still Available?}
    G -->|No| H([End: Booking Failed - Slot Taken])
    G -->|Yes| I[Lock Slot]
    I --> J[System Auto-creates Zoom Meeting]
    J --> K{Meeting Created?}
    K -->|No| L[Rollback: Release Slot + Mark Booking Failed]
    K -->|Yes| M([Booking CONFIRMED - Meeting URL ready])
```

### 1.2 Existing Automation Systems

List existing systems, databases, or legacy logic related to this process.

**NONE**

> *None — the process is currently performed manually or does not have a prior automated system in production.*

### 1.3 Non-Functional Requirements

Non-functional requirements serve as input for identifying Utility Service and Microservice Candidates in step 2.7.

| Requirement  | Description |
|--------------|-------------|
| Security     | All API endpoints are protected via JWT-based authentication. The role claim (`admin`, `investor`, `founder`, `user`) extracted from the token controls access to approval and booking actions. |
| Consistency  | The system must maintain strong consistency between Booking status and Slot availability across services. A Saga pattern with compensating transactions ensures that a failed meeting creation causes the previously locked slot to be released automatically. |
| Scalability  | The Scheduling Service must handle high concurrent booking requests and prevent race conditions (two startups booking the same slot simultaneously) using pessimistic database locking. |

---

## Part 2 — REST/Microservices Modeling

### 2.1 Decompose Business Process & 2.2 Filter Unsuitable Actions

Decompose the process from 1.1 into granular actions. Mark actions unsuitable for service encapsulation.

| # | Action | Actor | Description | Suitable? |
|---|--------|-------|-------------|-----------|
| 1 | Register / Login | Startup, Investor | User creates an account or authenticates, receiving a signed JWT token with role claims. | ✅ |
| 2 | Submit Pitch Request | Startup | Startup submits a pitch application with title and pitch deck URL, creating a `PitchRequest` record with status `REGISTERED`. | ✅ |
| 3 | Review Pitch Request | Admin / Investor | Admin or Investor manually reads the pitch deck and decides to approve or reject. | ❌ |
| 4 | Approve / Reject Pitch Request | Admin / Investor | System records the reviewer's decision, updating `PitchRequest` status to `APPROVED` or `REJECTED`. | ✅ |
| 5 | Create Pitch Slot | Investor | Investor defines an available time slot (date, start/end time) in the Scheduling Service. | ✅ |
| 6 | Browse Available Slots | Startup | Startup views slots with status `AVAILABLE` to choose from. | ✅ |
| 7 | Book a Pitch Slot | Startup | Startup selects a slot, creating a `PitchBooking` record with status `INITIALIZED`. | ✅ |
| 8 | Lock Pitch Slot | System | System atomically checks slot availability and changes status to `BOOKED` to prevent concurrent double-booking. | ✅ |
| 9 | Auto-create Virtual Meeting | System | System automatically generates a Zoom meeting URL linked to the confirmed booking. | ✅ |
| 10 | Release Slot (Compensation) | System | If meeting creation fails, the system releases the slot (`BOOKED` → `AVAILABLE`) as a compensating transaction. | ✅ |
| 11 | Confirm / Fail Booking | System | System finalizes the booking status to `CONFIRMED` on success or `FAILED` on any step failure. | ✅ |
| 12 | Cancel Booking | Startup | Startup manually cancels an active booking; the slot is released and a history record is created. | ✅ |

> Actions marked ❌: manual-only, require human judgment, or cannot be encapsulated as a service.

### 2.3 Entity Service Candidates

Identify business entities and group reusable (agnostic) actions into Entity Service Candidates.

| Entity | Service Candidate | Agnostic Actions |
|--------|-------------------|------------------|
| User | User Service | Register user / Authenticate user / Get user list / Update user / Get user statistics |
| Pitch Request | Booking Service | Create pitch request / Approve pitch request / Reject pitch request / Get pitch requests by startup |
| Pitch Booking | Booking Service | Create booking / Get booking details / Cancel booking / Get booking history |
| Pitch Slot | Scheduling Service | Create pitch slot / Get available slots / Lock slot / Release slot / Update slot status |
| Availability Template | Scheduling Service | Create availability template / Get templates by investor |
| Meeting | Meeting Service | Create meeting / Get meeting details / Update meeting status |

### 2.4 Task Service Candidate

Group process-specific (non-agnostic) actions into a Task Service Candidate.

| Non-agnostic Action | Task Service Candidate |
|---------------------|------------------------|
| Coordinate: submit booking → lock slot → auto-create meeting → confirm booking or compensate on failure | Booking Task Service (Saga Coordinator) |

### 2.5 Identify Resources

Map entities/processes to REST URI Resources.

| Entity / Process | Resource URI | Owned By |
|------------------|--------------|----------|
| User registration | `/register/` | User Service |
| User login | `/login/` | User Service |
| User entity | `/users/` | User Service |
| Pitch Request | `/api/pitch-requests/` | Booking Service |
| Pitch Request (approve) | `/api/pitch-requests/{id}/approve/` | Booking Service |
| Pitch Request (reject) | `/api/pitch-requests/{id}/reject/` | Booking Service |
| Pitch Booking | `/api/pitch-bookings/` | Booking Service |
| Pitch Booking (cancel) | `/api/pitch-bookings/{id}/cancel/` | Booking Service |
| Availability Template | `/availability-templates/` | Scheduling Service |
| Pitch Slot | `/pitch-slots/` | Scheduling Service |
| Pitch Slot (lock/release) | `/pitch-slots/{id}/update_status/` | Scheduling Service |
| Meeting | `/meetings/` | Meeting Service |

### 2.6 Associate Capabilities with Resources and Methods

| Service Candidate | Capability | Resource | HTTP Method |
|-------------------|------------|----------|-------------|
| User Service | Register | `/register/` | POST |
| User Service | Login | `/login/` | POST |
| User Service | Get / Update / Delete user | `/users/{id}/` | GET / PATCH / DELETE |
| User Service | Get user statistics | `/users/stats/` | GET |
| Booking Service | Submit pitch request | `/api/pitch-requests/` | POST |
| Booking Service | List pitch requests | `/api/pitch-requests/` | GET |
| Booking Service | Approve pitch request | `/api/pitch-requests/{id}/approve/` | POST |
| Booking Service | Reject pitch request | `/api/pitch-requests/{id}/reject/` | POST |
| Booking Service | Create booking | `/api/pitch-bookings/` | POST |
| Booking Service | Cancel booking | `/api/pitch-bookings/{id}/cancel/` | POST |
| Scheduling Service | Create availability template | `/availability-templates/` | POST |
| Scheduling Service | Get templates by investor | `/availability-templates/by_investor/` | GET |
| Scheduling Service | Create pitch slot | `/pitch-slots/` | POST |
| Scheduling Service | List available slots | `/pitch-slots/?status=AVAILABLE` | GET |
| Scheduling Service | Update slot status (lock/release) | `/pitch-slots/{id}/update_status/` | PATCH |
| Scheduling Service | Get slot statistics | `/pitch-slots/stats/` | GET |
| Meeting Service | Create meeting | `/meetings/` | POST |
| Meeting Service | List meetings | `/meetings/` | GET |
| Meeting Service | Update meeting status | `/meetings/{id}/` | PATCH |

### 2.7 Utility Service & Microservice Candidates

Based on Non-Functional Requirements (1.3) and Processing Requirements, identify cross-cutting utility logic or logic requiring high autonomy/performance.

| Candidate | Type | Justification |
|-----------|------|---------------|
| Scheduling Service | Microservice | Requires high autonomy and strict concurrency control. Uses pessimistic locking during slot reservation to prevent two concurrent bookings from acquiring the same slot simultaneously. |
| Booking Service | Microservice | Acts as the Saga initiator and result aggregator. Manages the distributed booking transaction and compensating logic across multiple bounded contexts. |
| Meeting Service | Microservice | Auto-creates virtual meeting rooms asynchronously in response to confirmed slot reservations. Communicates with Scheduling Service to retrieve slot timing data. |
| Web BFF (Backend-For-Frontend) | Utility Service | Cross-cutting aggregation layer that proxies and composes data from all downstream microservices, and enforces role-based access control using the JWT role claim. |
| Notification Service *(planned)* | Utility Service | Cross-cutting concern to asynchronously send confirmation emails to Startup and Investor once a booking is `CONFIRMED`. |

### 2.8 Service Composition Candidates

Interaction diagram showing how Service Candidates collaborate to fulfil the Pitch Booking business process.

```mermaid
sequenceDiagram
    participant Client as Client (Browser)
    participant GW as API Gateway
    participant BFF as Web BFF
    participant US as User Service
    participant BS as Booking Service
    participant SS as Scheduling Service
    participant MS as Meeting Service

    %% Step 1: Authentication
    Client->>GW: POST /users/login/
    GW->>BFF: Forward
    BFF->>US: POST /login/
    US-->>BFF: JWT Token (role, username, email)
    BFF-->>Client: 200 OK + JWT

    %% Step 2: Submit Pitch Request
    Client->>GW: POST /pitch/submit/ + JWT
    GW->>BFF: Forward
    BFF->>BS: POST /api/pitch-requests/
    BS-->>BFF: 201 Created (PitchRequest: REGISTERED)
    BFF-->>Client: 201 Created

    %% Step 3: Approve Pitch Request
    Client->>GW: POST /pitch/{id}/approve/ (Admin or Investor role)
    GW->>BFF: Forward
    BFF->>BS: POST /api/pitch-requests/{id}/approve/
    BS-->>BFF: 200 OK (PitchRequest: APPROVED)
    BFF-->>Client: 200 OK

    %% Step 4: Book a Slot — Saga Begins
    Client->>GW: POST /api/pitch-bookings/ (pitch_slot_id)
    GW->>BFF: Forward
    BFF->>BS: POST /api/pitch-bookings/
    BS-->>BFF: 201 Created (PitchBooking: INITIALIZED)
    BFF-->>Client: 201 Created

    %% Saga Step 1: Lock the slot
    BS->>SS: PATCH /pitch-slots/{id}/update_status/ (status: BOOKED)

    alt Slot is AVAILABLE
        SS-->>BS: 200 OK (Slot BOOKED)

        %% Saga Step 2: Auto-create meeting
        BS->>MS: POST /meetings/ (booking_id, slot timing)
        MS->>SS: GET /pitch-slots/{id}/ (fetch start/end time)
        SS-->>MS: start_time, end_time
        MS->>MS: Create Meeting (Zoom URL)

        alt Meeting Created Successfully
            MS-->>BS: 201 Created (Meeting)
            BS->>BS: booking.status = CONFIRMED ✅
        else Meeting Creation Failed
            MS-->>BS: Error
            Note over BS,SS: SAGA COMPENSATION
            BS->>SS: PATCH /pitch-slots/{id}/update_status/ (status: AVAILABLE)
            BS->>BS: booking.status = FAILED ❌
        end

    else Slot is NOT available
        SS-->>BS: 409 Conflict
        BS->>BS: booking.status = FAILED ❌
    end
```

---

## Part 3 — Service-Oriented Design

### 3.1 Uniform Contract Design

Service Contract specification for each service. All APIs use `Content-Type: application/json`.

**User Service** (port 4001):

| Endpoint | Method | Media Type | Response Codes |
|----------|--------|------------|----------------|
| `/register/` | POST | application/json | 201 Created, 400 Bad Request |
| `/login/` | POST | application/json | 200 OK, 401 Unauthorized, 403 Forbidden (Banned) |
| `/users/` | GET | application/json | 200 OK |
| `/users/{id}/` | GET / PATCH / DELETE | application/json | 200 OK, 400 Bad Request, 404 Not Found |
| `/users/stats/` | GET | application/json | 200 OK |
| `/health/` | GET | application/json | 200 OK |

**Booking Service** (port 4009):

| Endpoint | Method | Media Type | Response Codes |
|----------|--------|------------|----------------|
| `/api/pitch-requests/` | GET / POST | application/json | 200 OK, 201 Created, 400 Bad Request |
| `/api/pitch-requests/{id}/approve/` | POST | application/json | 200 OK, 404 Not Found |
| `/api/pitch-requests/{id}/reject/` | POST | application/json | 200 OK, 404 Not Found |
| `/api/pitch-bookings/` | GET / POST | application/json | 200 OK, 201 Created, 400 Bad Request |
| `/api/pitch-bookings/{id}/cancel/` | POST | application/json | 200 OK, 400 Bad Request |
| `/api/pitch-booking-history/` | GET | application/json | 200 OK |
| `/health/` | GET | application/json | 200 OK |

**Scheduling Service** (port 4008):

| Endpoint | Method | Media Type | Response Codes |
|----------|--------|------------|----------------|
| `/availability-templates/` | GET / POST | application/json | 200 OK, 201 Created, 400 Bad Request |
| `/availability-templates/by_investor/` | GET | application/json | 200 OK, 400 Bad Request |
| `/pitch-slots/` | GET / POST | application/json | 200 OK, 201 Created, 400 Bad Request |
| `/pitch-slots/{id}/` | GET / PATCH / DELETE | application/json | 200 OK, 404 Not Found |
| `/pitch-slots/{id}/update_status/` | PATCH | application/json | 200 OK, 400 Bad Request, 404 Not Found |
| `/pitch-slots/stats/` | GET | application/json | 200 OK |
| `/health/` | GET | application/json | 200 OK |

**Meeting Service** (port 4010):

| Endpoint | Method | Media Type | Response Codes |
|----------|--------|------------|----------------|
| `/meetings/` | GET / POST | application/json | 200 OK, 201 Created, 400 Bad Request |
| `/meetings/{id}/` | GET / PATCH / DELETE | application/json | 200 OK, 400 Bad Request, 404 Not Found |
| `/health/` | GET | application/json | 200 OK |

---

### 3.2 Service Logic Design

Internal processing flow for core services.

**1. Booking Service — Saga Coordinator:**

This flow illustrates the Booking Service's role in managing the distributed transaction: initiating the booking, coordinating the slot lock and meeting creation, and executing compensating transactions on failure.

```mermaid
flowchart TD
    A[Receive POST /api/pitch-bookings/] --> B[Validate payload]
    B -->|Invalid| C[Return 400 Bad Request]
    B -->|Valid| D["Create PitchBooking (status: INITIALIZED)"]
    D --> E["Call Scheduling Service: PATCH /pitch-slots/{id}/update_status (BOOKED)"]

    E --> F{Slot locked?}
    F -->|No: 409 Conflict| G["booking.status = FAILED ❌"]
    G --> H[Return 409 Conflict]

    F -->|Yes| I["Call Meeting Service: POST /meetings/"]
    I --> J{Meeting created?}

    J -->|Yes| K["booking.status = CONFIRMED ✅"]
    K --> L[Return 201 Created]

    J -->|No| M[COMPENSATE: Call Scheduling Service to release slot]
    M --> N["booking.status = FAILED ❌"]
    N --> O[Return 500 Internal Server Error]
```

**2. Scheduling Service — Concurrency Control & Compensation:**

This flow highlights how the Scheduling Service ensures strict consistency and prevents race conditions (double-booking) using pessimistic locking, and how it handles a release request when the booking flow needs to be rolled back.

```mermaid
flowchart TD
    A["Receive PATCH /pitch-slots/{id}/update_status/"] --> B{Validate Request}
    B -->|Invalid| C[Return 400 Bad Request]
    B -->|Valid| D[Acquire Pessimistic Lock on Slot record]

    D --> E{Requested status == BOOKED?}

    E -->|Yes| F{Current status == AVAILABLE?}
    F -->|No| G[Release Lock]
    G --> H[Return 409 Conflict]
    F -->|Yes| I[slot.status = BOOKED]
    I --> J[Release Lock]
    J --> K[Return 200 OK]

    E -->|No: AVAILABLE - release| L[slot.status = AVAILABLE]
    L --> M[Release Lock]
    M --> N[Return 200 OK]
```

**3. Meeting Service — Auto-creation:**

This flow shows how the Meeting Service auto-creates a virtual meeting room when called by the Booking Service, fetching slot timing data from the Scheduling Service before creating the meeting record.

```mermaid
flowchart TD
    A["Receive POST /meetings/ (booking_id, pitch_slot_id)"] --> B["GET /pitch-slots/{id}/ from Scheduling Service"]
    B --> C{Response OK?}
    C -->|Yes| D[Extract start_time and end_time]
    C -->|No| E[Use fallback: start_time = now + 30 min]

    D --> F["Meeting.create(booking_id, Zoom URL, start_time, end_time, status: ONGOING)"]
    E --> F

    F --> G{Created?}
    G -->|Yes| H[Return 201 Created]
    G -->|No| I[Return 500 Internal Server Error]
```

---
