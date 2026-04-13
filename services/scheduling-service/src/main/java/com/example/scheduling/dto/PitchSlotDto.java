package com.example.scheduling.dto;

import lombok.Data;

import java.time.LocalDateTime;

/**
 * DTO for PitchSlot.
 * Status is returned as a String to match Django's CharField output: "AVAILABLE", "BOOKED", "BLOCKED".
 */
@Data
public class PitchSlotDto {

    private Long id;

    private Long investorId;        // → investor_id

    private LocalDateTime startTime; // → start_time

    private LocalDateTime endTime;   // → end_time

    private String status;           // "AVAILABLE" | "BOOKED" | "BLOCKED"

    private LocalDateTime createdAt; // → created_at

    private LocalDateTime updatedAt; // → updated_at
}
