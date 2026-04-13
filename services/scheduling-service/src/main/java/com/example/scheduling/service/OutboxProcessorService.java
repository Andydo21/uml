package com.example.scheduling.service;

import com.example.scheduling.kafka.KafkaProducerService;
import com.example.scheduling.model.SchedulingOutboxEvent;
import com.example.scheduling.repository.SchedulingOutboxEventRepository;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;

/**
 * Polls the scheduling_outbox_events table and publishes events to Kafka.
 * Equivalent to Django's run_outbox_processor management command.
 *
 * Runs every 1 second (fixedDelay = 1000ms after previous execution completes).
 */
@Service
@RequiredArgsConstructor
@Slf4j
public class OutboxProcessorService {

    private final SchedulingOutboxEventRepository outboxRepository;
    private final KafkaProducerService kafkaProducerService;
    private final ObjectMapper objectMapper;

    @Scheduled(fixedDelay = 1000)
    @Transactional
    public void processOutboxEvents() {
        List<SchedulingOutboxEvent> events =
                outboxRepository.findTop100ByProcessedFalseOrderByCreatedAtAsc();

        if (events.isEmpty()) {
            return;
        }

        for (SchedulingOutboxEvent event : events) {
            try {
                log.debug("Processing outbox event {}: {}", event.getId(), event.getEventType());

                // Parse the stored JSON payload
                JsonNode payloadNode = objectMapper.readTree(event.getPayload());

                // Publish to Kafka in the same format as Django: {event_type, data}
                kafkaProducerService.publishEvent("pitching_events", event.getEventType(), payloadNode);

                // Mark as processed
                event.setProcessed(true);
                event.setProcessedAt(LocalDateTime.now());
                outboxRepository.save(event);

                log.info("Outbox event {} ({}) published to Kafka", event.getId(), event.getEventType());

            } catch (Exception e) {
                log.error("Error processing outbox event {}: {}", event.getId(), e.getMessage(), e);
            }
        }
    }
}
