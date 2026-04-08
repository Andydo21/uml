# docs/asset

## Purpose
Stores diagrams and static assets referenced by markdown docs.

## Current Files

| File | Description |
|------|-------------|
| `architecture-overview.png` | High-level microservices architecture diagram (all services, layers, infrastructure) |
| `booking-saga-sequence.png` | Sequence diagram for the end-to-end pitch booking saga flow |
| `deployment-topology.png` | Deployment topology showing Docker containers, ports, and zones |

## Referenced In
- `docs/architecture.md` — Section 6 (Architecture Diagram)
- `docs/analysis-and-design.md` — Section 1.1 (Process Diagram), Section 2.8 (Service Composition)

## Naming Convention
- Use kebab-case: `my-diagram-name.png`
- Preferred formats: `.png` for raster, `.svg` for vector/scalable diagrams

## Suggested Additional Assets
- `booking-saga-state-machine.png` — State diagram: INITIALIZED → SLOT_RESERVED → MEETING_CREATED → CONFIRMED
- `service-communication-matrix.png` — Visual of inter-service REST/Kafka communication
