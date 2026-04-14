# Pitch-Booking & Startup Ecosystem

[![Stars](https://img.shields.io/github/stars/jnp2018/e01-mid-project-002006139?style=social)](https://github.com/jnp2018/e01-mid-project-002006139/stargazers)
[![Forks](https://img.shields.io/github/forks/jnp2018/e01-mid-project-002006139?style=social)](https://github.com/jnp2018/e01-mid-project-002006139/network/members)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> Nền tảng quản lý hệ sinh thái startup giúp founder, investor, và admin phối hợp quy trình pitch booking, điều phối lịch họp, phản hồi và theo dõi cơ hội đầu tư theo kiến trúc microservices.

> **New to this repo?** See [GETTING_STARTED.md](GETTING_STARTED.md) for setup instructions and workflow guide.

---

## Team Members

| Name | Student ID | Role | Contribution |
|------|------------|------|-------------|
| Đỗ Đăng An | N/A | Nhóm trưởng / Team Leader | Phát triển **Booking Service**, triển khai **Kafka Saga, Transactional Outbox, và Idempotency** |
| Phạm Thành Hùng | B22DCAT139 | Thành viên | Phát triển **Scheduling Service**, triển khai **Kafka Saga, Transactional Outbox, và Idempotency** |
| Phan An | N/A | Thành viên | Phát triển **Meeting Service**, triển khai **Kafka Saga, Transactional Outbox, và Idempotency** |

Phase 4 update: Team completed implementation alignment, gateway routing updates, and compose orchestration refresh on 2026-04-13.

---

## Business Process

Hệ thống tự động hóa quy trình Startup Pitch Booking trong domain Startup Ecosystem:
- Founder đăng ký, cập nhật profile startup và gửi yêu cầu pitch.
- Hệ thống điều phối slot, tạo meeting, cập nhật trạng thái booking.
- Notification gửi kết quả cho các bên liên quan.
- Sau phiên pitch, hệ thống lưu feedback, recommendation, resource và funding records.

Actors chính: Founder, Investor, Administrator, System.

---

## Architecture

```mermaid
graph LR
    U[User] --> APISIX[APISIX Gateway :80]
    APISIX --> WBFF[Web BFF :3001]
    APISIX --> ABFF[Admin BFF :3002]
    APISIX --> FE[Frontend Service :3000]

    WBFF --> USER[User Service :4001]
    WBFF --> STARTUP[Startup Service :4002]
    WBFF --> BOOKING[Booking Service :4009]
    WBFF --> SCHED[Scheduling Service :4008]
    WBFF --> MEETING[Meeting Service :4010]
    WBFF --> NOTI[Notification Service :4007]

    ABFF --> USER
    ABFF --> STARTUP
    ABFF --> BOOKING
```

| Component | Responsibility | Tech Stack | Port |
|-----------|----------------|------------|------|
| Frontend Service | Serve web/admin static UI | Nginx (containerized static frontend) | 3000 |
| API Gateway | Ingress routing, traffic control | Apache APISIX | 80, 9180 |
| Web BFF | Client-facing API aggregation | Django REST Framework | 3001 |
| Admin BFF | Admin API aggregation and moderation actions | Django REST Framework | 3002 |
| Core Services | Domain logic for user/startup/booking/scheduling/meeting/... | Django + PostgreSQL | 4001-4011 |

### Service Tech Stack Matrix

| Service | Primary Stack | Runtime Port |
|---------|---------------|--------------|
| user-service | Python 3.11, Django REST Framework, PostgreSQL | 4001 |
| startup-service | Python 3.11, Django REST Framework, PostgreSQL | 4002 |
| funding-service | Python 3.11, Django REST Framework, PostgreSQL | 4004 |
| resource-service | Python 3.11, Django REST Framework, PostgreSQL | 4005 |
| matchmaking-service | Python 3.11, Django REST Framework, PostgreSQL | 4006 |
| notification-service | Python 3.11, Django REST Framework, PostgreSQL, Redis/Channels | 4007 |
| scheduling-service | Python 3.11, Django REST Framework, PostgreSQL | 4008 |
| booking-service | Python 3.11, Django REST Framework, PostgreSQL | 4009 |
| meeting-service | Python 3.11, Django REST Framework, PostgreSQL | 4010 |
| feedback-service | Python 3.11, Django REST Framework, PostgreSQL | 4011 |

> Full documentation: [docs/architecture.md](docs/architecture.md) · [docs/analysis-and-design.md](docs/analysis-and-design.md)

---

## Class Diagram

```mermaid
classDiagram
    class User {
        +int id
        +String username
        +String password
        +String fullName
        +String role
        +String status
        +login()
    }

    class Hotel {
        +int id
        +String name
        +String address
        +String hotline
        +String status
    }

    class Room {
        +int id
        +String name
        +String type
        +float price
        +String status
    }

    class Client {
        +int id
        +String fullName
        +String idCard
        +String phoneNumber
    }

    class Booking {
        +int id
        +Date bookDate
        +Date checkinDate
        +Date checkoutDate
        +float deposit
        +String status
    }

    class BookedRoom {
        +float actualPrice
        +Date actualCheckin
        +Date actualCheckout
    }

    class Bill {
        +int id
        +Date paymentDate
        +float totalAmount
        +String paymentMethod
    }

    class Service {
        +int id
        +String name
        +float price
    }

    Hotel "1" *-- "*" Room : composition
    Client "1" o-- "*" Booking : aggregation
    Booking "1" -- "*" BookedRoom : association
    Room "1" -- "*" BookedRoom : association
    Booking "1" o-- "*" Bill : aggregation
    User "1" -- "*" Bill : association
    BookedRoom "*" -- "*" Service : association
```

---

## Getting Started

```bash
# Clone
git clone https://github.com/jnp2018/e01-mid-project-002006139.git
cd e01-mid-project-002006139

# Build and run
docker compose up -d --build

# Configure APISIX routes
python setup_apisix_routes.py
```

### Verify

```bash
curl http://localhost/health
curl http://localhost/web/health/
curl http://localhost/admin/health/
curl http://localhost/ui/
```

---

## API Documentation

- [Web BFF API](docs/api-specs/web-bff.yaml)
- [User Service API](docs/api-specs/user-service.yaml)
- [Booking Service API](docs/api-specs/booking-service.yaml)
- [Scheduling Service API](docs/api-specs/scheduling-service.yaml)
- [Meeting Service API](docs/api-specs/meeting-service.yaml)

---

## License

This project uses the [MIT License](LICENSE).

> Template by [Hung Dang](https://github.com/hungdn1701) · [Template guide](GETTING_STARTED.md)
