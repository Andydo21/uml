package com.example.scheduling.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import lombok.Data;

/**
 * DTO for PATCH /pitch-slots/{id}/update_status/
 * Equivalent to Django's PitchSlotStatusUpdateSerializer (fields = ['status']).
 */
@Data
public class PitchSlotStatusUpdateDto {

    @NotBlank(message = "status is required")
    @Pattern(regexp = "AVAILABLE|BOOKED|BLOCKED", message = "status must be AVAILABLE, BOOKED, or BLOCKED")
    private String status;
}
