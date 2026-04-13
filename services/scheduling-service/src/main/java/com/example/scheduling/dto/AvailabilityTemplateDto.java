package com.example.scheduling.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.Data;

import java.time.LocalDateTime;
import java.time.LocalTime;

/**
 * DTO for AvailabilityTemplate.
 * Field names in Java (camelCase) are automatically serialized to snake_case
 * via the global SNAKE_CASE Jackson naming strategy.
 * Exception: isActive uses explicit @JsonProperty to avoid Lombok getter conflict.
 */
@Data
public class AvailabilityTemplateDto {

    private Long id;

    private Long investorId;       // → investor_id

    private Integer dayOfWeek;     // → day_of_week (0=Mon, 6=Sun)

    private LocalTime startTime;   // → start_time

    private LocalTime endTime;     // → end_time

    @JsonProperty("is_active")
    private Boolean isActive;

    private LocalDateTime createdAt;  // → created_at
}
