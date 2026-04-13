package com.example.scheduling.dto;

import jakarta.servlet.http.HttpServletRequest;
import lombok.Data;

import java.util.Map;

/**
 * Carries Saga propagation headers forwarded from the BFF/API Gateway.
 * Equivalent to Django's _outbox_payload_with_saga_meta() helper.
 */
@Data
public class SagaMeta {

    private final String sagaId;
    private final String correlationId;
    private final String idempotencyKey;

    public static SagaMeta from(HttpServletRequest request) {
        return new SagaMeta(
                request.getHeader("X-Saga-Id"),
                request.getHeader("X-Correlation-Id"),
                request.getHeader("Idempotency-Key")
        );
    }

    /** Enriches an outbox payload map with saga metadata fields. */
    public void enrich(Map<String, Object> payload) {
        if (sagaId != null && !sagaId.isBlank())           payload.put("_saga_id", sagaId);
        if (correlationId != null && !correlationId.isBlank()) payload.put("_correlation_id", correlationId);
        if (idempotencyKey != null && !idempotencyKey.isBlank()) payload.put("_idempotency_key", idempotencyKey);
    }
}
