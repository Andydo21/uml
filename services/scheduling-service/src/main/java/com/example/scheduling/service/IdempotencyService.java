package com.example.scheduling.service;

import com.example.scheduling.model.SchedulingIdempotencyRecord;
import com.example.scheduling.repository.SchedulingIdempotencyRecordRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.HexFormat;
import java.util.Optional;

/**
 * DB-based idempotency service.
 * Replicates Django's _get_replayed_response / _store_idempotent_response view helpers.
 */
@Service
@RequiredArgsConstructor
@Slf4j
public class IdempotencyService {

    private final SchedulingIdempotencyRecordRepository repository;

    public String computeHash(String input) {
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            byte[] hashBytes = digest.digest(input.getBytes(StandardCharsets.UTF_8));
            return HexFormat.of().formatHex(hashBytes);
        } catch (Exception e) {
            throw new RuntimeException("Failed to compute SHA-256 hash", e);
        }
    }

    public Optional<SchedulingIdempotencyRecord> findByKey(String key) {
        return repository.findByKey(key);
    }

    /** Saves or updates an idempotency record. Uses REQUIRES_NEW to commit independently. */
    @Transactional(propagation = Propagation.REQUIRES_NEW)
    public void saveRecord(String key, String endpoint, String requestHash,
                           int responseStatus, String responseBody) {
        SchedulingIdempotencyRecord record = repository.findByKey(key)
                .orElse(new SchedulingIdempotencyRecord());
        record.setKey(key);
        record.setEndpoint(endpoint);
        record.setRequestHash(requestHash);
        record.setResponseStatus(responseStatus);
        record.setResponseBody(responseBody != null ? responseBody : "{}");
        repository.save(record);
    }
}
