package com.example.scheduling.kafka;

import com.example.scheduling.service.SagaHandlerService;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.stereotype.Component;

/**
 * Kafka consumer for the scheduling service.
 * Listens on 'pitching_events' and delegates Saga logic to SagaHandlerService.
 *
 * Equivalent to Django's run_kafka_consumer management command.
 *
 * Note: SagaHandlerService is a separate @Service so that @Transactional
 * proxy works correctly (avoids self-invocation proxy bypass issue).
 */
@Component
@RequiredArgsConstructor
@Slf4j
public class KafkaConsumerService {

    private final SagaHandlerService sagaHandlerService;
    private final ObjectMapper objectMapper;

    @KafkaListener(topics = "pitching_events", groupId = "scheduling-service-group")
    public void onMessage(String message) {
        try {
            JsonNode json = objectMapper.readTree(message);
            String eventType = json.path("event_type").asText("");
            JsonNode data = json.path("data");

            log.debug("Received Kafka event: {}", eventType);

            switch (eventType) {
                case "pitch_booking_initiated" -> sagaHandlerService.handleBookingInitiated(data);
                case "meeting_failed"          -> sagaHandlerService.handleCompensation(data);
                default                        -> log.debug("Skipping unhandled event: {}", eventType);
            }

        } catch (Exception e) {
            log.error("Error processing Kafka message: {}", e.getMessage(), e);
        }
    }
}
