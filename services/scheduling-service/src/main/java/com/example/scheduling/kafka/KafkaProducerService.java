package com.example.scheduling.kafka;

import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.stereotype.Service;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Kafka producer service.
 * Publishes events in the Django-compatible format:
 *   {"event_type": "...", "data": {...}}
 *
 * Equivalent to Django's KafkaProducer.publish_event()
 */
@Service
@RequiredArgsConstructor
@Slf4j
public class KafkaProducerService {

    private final KafkaTemplate<String, String> kafkaTemplate;
    private final ObjectMapper objectMapper;

    /**
     * @param topic     Kafka topic
     * @param eventType Event type string (e.g. "slot_confirmed")
     * @param data      Event payload (Map or JsonNode)
     */
    public void publishEvent(String topic, String eventType, Object data) {
        try {
            // Build the Kafka message in Django-compatible format
            Map<String, Object> message = new LinkedHashMap<>();
            message.put("event_type", eventType);
            message.put("data", data);

            String messageJson = objectMapper.writeValueAsString(message);

            // Use the data ID as the Kafka message key (same as Django)
            String key = extractId(data);

            kafkaTemplate.send(topic, key, messageJson);
            log.info("Published '{}' to topic '{}' (key={})", eventType, topic, key);

        } catch (Exception e) {
            log.error("Failed to publish event '{}' to Kafka: {}", eventType, e.getMessage(), e);
        }
    }

    private String extractId(Object data) {
        try {
            if (data instanceof Map<?, ?> map) {
                Object id = map.get("id");
                return id != null ? id.toString() : "";
            }
            // For JsonNode
            String json = objectMapper.writeValueAsString(data);
            Map<?, ?> map = objectMapper.readValue(json, Map.class);
            Object id = map.get("id");
            return id != null ? id.toString() : "";
        } catch (Exception e) {
            return "";
        }
    }
}
