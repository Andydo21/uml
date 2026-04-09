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
| Phan Hoàng An | N/A | Backend Lead | Thiết kế domain service cốt lõi, chuẩn hóa API và health endpoints |
| Đỗ Đăng An | N/A | Platform & Integration Engineer | Tích hợp APISIX routing, Docker Compose, BFF-service orchestration |
| Phạm Thành Hùng | B22DCAT139 | Backend Engineer & Documentation | Triển khai business flow booking/meeting/feedback và hoàn thiện tài liệu kiến trúc |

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

> Full documentation: [docs/architecture.md](docs/architecture.md) · [docs/analysis-and-design.md](docs/analysis-and-design.md)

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

- [Admin BFF API](docs/api-specs/admin-bff.yaml)
- [Web BFF API](docs/api-specs/web-bff.yaml)
- [User Service API](docs/api-specs/user-service.yaml)
- [Startup Service API](docs/api-specs/startup-service.yaml)
- [Booking Service API](docs/api-specs/booking-service.yaml)
- [Scheduling Service API](docs/api-specs/scheduling-service.yaml)
- [Meeting Service API](docs/api-specs/meeting-service.yaml)
- [Notification Service API](docs/api-specs/notification-service.yaml)
- [Feedback Service API](docs/api-specs/feedback-service.yaml)
- [Funding Service API](docs/api-specs/funding-service.yaml)
- [Resource Service API](docs/api-specs/resource-service.yaml)
- [Matchmaking Service API](docs/api-specs/matchmaking-service.yaml)

---

## License

This project uses the [MIT License](LICENSE).

> Template by [Hung Dang](https://github.com/hungdn1701) · [Template guide](GETTING_STARTED.md)
