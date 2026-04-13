package com.example.scheduling.model;

import jakarta.persistence.*;
import lombok.Data;
import lombok.NoArgsConstructor;
import lombok.AllArgsConstructor;

import java.time.LocalDateTime;

/**
 * Maps to Django model: SchedulingIdempotencyRecord
 * Table: scheduling_idempotency_records
 *
 * Stores idempotency records to replay responses for duplicate requests.
 * Equivalent to Django's view-level _get_replayed_response / _store_idempotent_response.
 */
@Entity
@Table(name = "scheduling_idempotency_records")
@Data
@NoArgsConstructor
@AllArgsConstructor
public class SchedulingIdempotencyRecord {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "key", length = 255, unique = true, nullable = false)
    private String key;

    @Column(name = "endpoint", length = 255)
    private String endpoint;

    @Column(name = "request_hash", length = 64)
    private String requestHash;

    @Column(name = "response_status")
    private Integer responseStatus;

    /** JSON string of the cached response body */
    @Column(name = "response_body", columnDefinition = "text")
    private String responseBody;

    @Column(name = "created_at", updatable = false)
    private LocalDateTime createdAt;

    @PrePersist
    protected void onCreate() {
        createdAt = LocalDateTime.now();
    }
}
