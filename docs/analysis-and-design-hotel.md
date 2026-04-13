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

- **Domain**: Hospitality / Hotel Management
- **Business Process**: Room Reservation and Payment Process
- **Actors**: Customer, Payment Gateway (External System)
- **Scope**:
    - **In scope**: creating a reservation record, applying a distributed lock on room inventory for the specific dates, routing the payment based on the chosen method (Pay Now/Pay Later), and executing compensating transactions (rollback) if the payment fails.
    - **Out of scope**: Room searching, filtering, UI rendering, and user management.

**Process Diagram:**

### 1.2 Existing Automation Systems

List existing systems, databases, or legacy logic related to this process.

**NONE**

> If none exist, state: *"None — the process is currently performed manually."*

### 1.3 Non-Functional Requirements

Non-functional requirements serve as input for identifying Utility Service and Microservice Candidates in step 2.7.

| Requirement    | Description |
|----------------|-------------|
| Security       | All payment-related communication must be encrypted via HTTPS and follow strict authorization rules. |
| Consistency    | The system must maintain strong consistency between Reservation status and Inventory availability (Saga Pattern). |
| Scalability    | Reservation Service must handle high concurrent traffic during peak seasons to prevent race conditions where two people book the same room. |

---

## Part 2 — REST/Microservices Modeling

### 2.1 Decompose Business Process & 2.2 Filter Unsuitable Actions

Decompose the process from 1.1 into granular actions. Mark actions unsuitable for service encapsulation.

| # | Action | Actor | Description | Suitable? |
|---|--------|-------|-------------|-----------|
| 1 | Submit reservation request | Customer | Customer sends reservation payload (Room ID, dates, payment method,Guest Contact Info). | ✅ |
| 2 | Create pending reservation | System | System creates a new reservation record with `PENDING` status. | ✅ |
| 3 | Lock room inventory | System | System temporarily deducts room availability to prevent overbooking. | ✅ |
| 4 | Input payment details | Customer | Customer enters credit card details on the third-party payment page. | ❌ |
| 5 | Return transaction status | Payment Gateway | Third-party gateway returns the payment result via webhook/callback. | ✅ |
| 6 | Finalize reservation status | System | System updates reservation to `CONFIRMED` or `CANCELLED` based on payment. | ✅ |
| 7 | Release room inventory | System | System releases the locked room if the payment step fails or times out. | ✅ |

> Actions marked ❌: manual-only, require human judgment, or cannot be encapsulated as a service.


### 2.3 Entity Service Candidates

Identify business entities and group reusable (agnostic) actions into Entity Service Candidates.

| Entity | Service Candidate | Agnostic Actions |
|--------|-------------------|------------------|
| Room / Inventory | Inventory Service | Check availability / Reserve room (Lock) / Release room (Unlock) |
| Reservation | Reservation Service | Create reservation (with Guest Info) / Update reservation status / Get reservation details |
| Payment | Payment Service | Create payment transaction / Update transaction status |

### 2.4 Task Service Candidate

Group process-specific (non-agnostic) actions into a Task Service Candidate.

| Non-agnostic Action | Task Service Candidate |
|---------------------|------------------------|
| Coordinate reservation creation -> Lock inventory -> Route payment logic -> Confirm or Compensate | Reservation Task Service (Saga Orchestrator) |

### 2.5 Identify Resources

Map entities/processes to REST URI Resources.

| Entity / Process | Resource URI | Owned By |
|------------------|--------------|----------|
| Room (reserve) | `/inventory/rooms/{id}/reserve` | Inventory Service |
| Room (release) | `/inventory/rooms/{id}/release` | Inventory Service |
| Reservation | `/reservations` | Reservation Service |
| Reservation (status) | `/reservations/{id}/status` | Reservation Service |
| Payment | `/payments` | Payment Service |
| Payment (status) | `/payments/{id}/status` | Payment Service |
| Task (orchestrate) | `/checkout` | Reservation Task Service |

### 2.6 Associate Capabilities with Resources and Methods

| Service Candidate | Capability | Resource | HTTP Method |
|-------------------|------------|----------|-------------|
| Inventory Service | Reserve room (Lock) | `/inventory/rooms/{id}/reserve` | POST |
| Inventory Service | Release room (Unlock) | `/inventory/rooms/{id}/release` | POST |
| Reservation Service | Create reservation | `/reservations` | POST |
| Reservation Service | Update status | `/reservations/{id}/status` | PATCH |
| Payment Service | Create payment | `/payments` | POST |
| Payment Service | Update payment status | `/payments/{id}/status` | PUT |
| Task Service | Initiate checkout | `/checkout` | POST |

### 2.7 Utility Service & Microservice Candidates

Based on Non-Functional Requirements (1.3) and Processing Requirements, identify cross-cutting utility logic or logic requiring high autonomy/performance.

| Candidate | Type | Justification |
|-----------|------|---------------|
| Inventory Service | Microservice | Requires high autonomy and strict concurrency control mechanisms (e.g., Redis distributed locking) to process high-volume read/write requests without race conditions. |
| Reservation Task Service | Microservice | Acts as the Saga Orchestrator. Needs to manage distributed transactions and execute compensating logic reliably across different bounded contexts. |
| Notification Service | Utility Service | Cross-cutting concern required to asynchronously send confirmation emails to the `guestInfo.email` provided in the reservation payload. |

### 2.8 Service Composition Candidates

Interaction diagram showing how Service Candidates collaborate to fulfill the business process.

```mermaid
sequenceDiagram
    participant GW as API Gateway
    participant TS as Reservation Task Service
    participant RS as Reservation Service
    participant InvS as Inventory Service
    participant PS as Payment Service

    %% Action 1: Submit Request
    Note over GW,TS: Payload includes Guest Contact Info
    GW->>TS: POST /checkout (roomId, guestInfo, paymentMethod)

    %% Action 2: Create Pending
    TS->>RS: POST /reservations (Status: PENDING)
    RS-->>TS: Reservation ID

    %% Action 3: Lock Inventory
    TS->>InvS: POST /reserve (Lock Inventory)
    InvS-->>TS: Room Locked

    alt paymentMethod == 'PAY_NOW'
        TS->>PS: POST /payments
        PS-->>TS: Payment URL / Pending
        TS-->>GW: Return 202 Accepted + Payment URL

        %% Action 5: Return transaction status
        Note over PS,TS: Action 5: Async Webhook from 3rd-party
        alt Payment Success
            PS-)TS: Webhook: Success
            %% Action 6: Finalize (Success)
            TS-)RS: PATCH /status (CONFIRMED)
        else Payment Failed / Timeout
            PS-)TS: Webhook: Failed
            Note over TS,InvS: SAGA COMPENSATION (Rollback)
            %% Action 7: Release Inventory
            TS-)InvS: POST /release (Unlock)
            %% Action 6: Finalize (Fail)
            TS-)RS: PATCH /status (CANCELLED)
        end

    else paymentMethod == 'PAY_LATER'
        %% Action 6: Finalize (Pay Later)
        TS->>RS: PATCH /status (CONFIRMED_PAY_LATER)
        RS-->>TS: OK
        TS-->>GW: Return 200 OK (Reservation Success)
    end
```

---

## Part 3 — Service-Oriented Design

### 3.1 Uniform Contract Design

Service Contract specification for each service. All APIs use `Content-Type: application/json`.

**Inventory Service** (port 8001):

| Endpoint | Method | Media Type | Response Codes |
|----------|--------|------------|----------------|
| `/inventory/rooms/{id}/reserve` | POST | application/json | 200 OK, 409 Conflict (Overbooked), 400 Bad Request |
| `/inventory/rooms/{id}/release` | POST | application/json | 200 OK, 400 Bad Request, 404 Not Found |
| `/health` | GET | application/json | 200 OK |

**Reservation Service** (port 8002):

| Endpoint | Method | Media Type | Response Codes |
|----------|--------|------------|----------------|
| `/reservations` | POST | application/json | 201 Created, 400 Bad Request |
| `/reservations/{id}` | GET | application/json | 200 OK, 404 Not Found |
| `/reservations/{id}/status` | PATCH | application/json | 200 OK, 400 Bad Request, 404 Not Found |
| `/health` | GET | application/json | 200 OK |

**Payment Service** (port 8003):

| Endpoint | Method | Media Type | Response Codes |
|----------|--------|------------|----------------|
| `/payments` | POST | application/json | 201 Created, 400 Bad Request |
| `/payments/{id}/status` | PUT | application/json | 200 OK, 400 Bad Request, 404 Not Found |
| `/health` | GET | application/json | 200 OK |

**Reservation Task Service - Saga Orchestrator** (port 8004):

| Endpoint | Method | Media Type | Response Codes |
|----------|--------|------------|----------------|
| `/checkout` | POST | application/json | 200 OK (Pay Later), 202 Accepted (Pay Now), 400 Bad Request, 409 Conflict |
| `/health` | GET | application/json | 200 OK |

> **Note on `/checkout` Endpoint:**
> - Returns `202 Accepted` along with a payment Gateway URL if `paymentMethod` is `PAY_NOW`.
> - Returns `200 OK` immediately if `paymentMethod` is `PAY_LATER`.

---

### 3.2 Service Logic Design

Internal processing flow for core services.

**1. Reservation Task Service (Saga Orchestrator):**

This flow illustrates the Orchestrator's role in managing the distributed transaction, handling the branching logic for Guest Checkout, and executing Compensating Transactions.

```mermaid
flowchart TD
    A[Receive POST /checkout] --> B[Parse Guest Info and Payload]
    B --> C[Call Reservation Service: POST /reservations]
    C --> D{Created?}
    D -->|No| E[Return 400 Bad Request]
    D -->|Yes: Status PENDING| F[Call Inventory Service: POST /reserve]

    F --> G{Lock Success?}
    G -->|No| H[Return 409 Conflict / Overbooked]
    G -->|Yes| I{Payment Method?}

    %% Branch: Pay Later
    I -->|PAY_LATER| J[Call Reservation: PATCH /status -> CONFIRMED_PAY_LATER]
    J --> K[Return 200 OK - Success]

    %% Branch: Pay Now
    I -->|PAY_NOW| L[Call Payment: POST /payments]
    L --> M[Return 202 Accepted + Payment URL]

    %% Async Webhook Processing
    N((Receive Webhook from Gateway)) --> O{Payment Success?}
    O -->|Yes| P[Call Reservation: PATCH /status -> CONFIRMED]

    %% Saga Compensation
    O -->|No / Timeout| Q[COMPENSATE: Call Inventory: POST /release]
    Q --> R[COMPENSATE: Call Reservation: PATCH /status -> CANCELLED]
```

**2. Inventory Service (Concurrency Control Focus):**

This flow highlights how the Inventory Service ensures strict consistency and prevents race conditions (overbooking) using pessimistic locking or distributed caching (e.g., Redis).

```mermaid
flowchart TD
    A[Receive POST /reserve] --> B{Validate Request}
    B -->|Invalid| C[Return 400 Bad Request]
    B -->|Valid| D[Acquire Distributed Lock for RoomID]

    D --> E{Check Available Capacity}
    E -->|Capacity <= 0| F[Release Lock]
    F --> G[Return 409 Conflict]

    E -->|Capacity > 0| H[Deduct Capacity / Insert Reservation Record]
    H --> I[Release Lock]
    I --> J[Return 200 OK]
```

---
