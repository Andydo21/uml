package com.example.scheduling.model;

import jakarta.persistence.*;
import lombok.Data;
import lombok.NoArgsConstructor;
import lombok.AllArgsConstructor;

import java.time.LocalDateTime;

/**
 * Maps to Django model: SchedulingOutboxEvent
 * Table: scheduling_outbox_events
 *
 * Implements the Transactional Outbox Pattern:
 * - Events are written atomically with business operations
 * - OutboxProcessorService polls and publishes to Kafka
 */
@Entity
@Table(name = "scheduling_outbox_events")
@Data
@NoArgsConstructor
@AllArgsConstructor
public class SchedulingOutboxEvent {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "event_type", length = 100, nullable = false)
    private String eventType;

    /** JSON string of the event payload (equivalent to Django JSONField) */
    @Column(name = "payload", columnDefinition = "text", nullable = false)
    private String payload;

    @Column(name = "created_at", updatable = false)
    private LocalDateTime createdAt;

    @Column(name = "processed", nullable = false)
    private Boolean processed = false;

    @Column(name = "processed_at")
    private LocalDateTime processedAt;

    @PrePersist
    protected void onCreate() {
        createdAt = LocalDateTime.now();
        if (processed == null) processed = false;
    }
}
