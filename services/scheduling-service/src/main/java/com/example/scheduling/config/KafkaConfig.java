package com.example.scheduling.config;

import org.apache.kafka.clients.admin.NewTopic;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.kafka.config.TopicBuilder;

/**
 * Kafka topic auto-creation.
 * Equivalent to the Django service subscribing to 'pitching_events'.
 */
@Configuration
public class KafkaConfig {

    @Bean
    public NewTopic pitchingEventsTopic() {
        return TopicBuilder.name("pitching_events")
                .partitions(1)
                .replicas(1)
                .build();
    }
}
