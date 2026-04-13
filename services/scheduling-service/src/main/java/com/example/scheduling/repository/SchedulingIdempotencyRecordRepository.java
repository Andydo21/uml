package com.example.scheduling.repository;

import com.example.scheduling.model.SchedulingIdempotencyRecord;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.Optional;

public interface SchedulingIdempotencyRecordRepository extends JpaRepository<SchedulingIdempotencyRecord, Long> {

    Optional<SchedulingIdempotencyRecord> findByKey(String key);
}
