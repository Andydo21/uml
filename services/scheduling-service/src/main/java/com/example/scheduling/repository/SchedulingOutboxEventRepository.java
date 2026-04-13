package com.example.scheduling.repository;

import com.example.scheduling.model.SchedulingOutboxEvent;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface SchedulingOutboxEventRepository extends JpaRepository<SchedulingOutboxEvent, Long> {

    /** Fetches up to 100 unprocessed events, oldest first (equivalent to Django [:100]) */
    List<SchedulingOutboxEvent> findTop100ByProcessedFalseOrderByCreatedAtAsc();
}
