package com.example.scheduling.controller;

import com.example.scheduling.dto.PitchSlotDto;
import com.example.scheduling.dto.PitchSlotStatusUpdateDto;
import com.example.scheduling.dto.SagaMeta;
import com.example.scheduling.model.PitchSlot;
import com.example.scheduling.service.PitchSlotService;
import jakarta.persistence.EntityNotFoundException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

/**
 * REST controller for PitchSlot.
 *
 * Replicates Django DRF Router URL patterns for PitchSlotViewSet:
 *   GET    /pitch-slots/
 *   POST   /pitch-slots/
 *   GET    /pitch-slots/{id}/
 *   PUT    /pitch-slots/{id}/
 *   PATCH  /pitch-slots/{id}/
 *   DELETE /pitch-slots/{id}/
 *   PATCH  /pitch-slots/{id}/update_status/
 *   GET    /pitch-slots/stats/
 *
 * Query params for list:
 *   ?investor_id=X   filter by investor
 *   ?status=Y        filter by status (AVAILABLE|BOOKED|BLOCKED)
 */
@RestController
@RequiredArgsConstructor
public class PitchSlotController {

    private final PitchSlotService service;

    // ─── List (with optional filters) ────────────────────────────────────────

    @GetMapping({"/pitch-slots", "/pitch-slots/"})
    public ResponseEntity<List<PitchSlotDto>> list(
            @RequestParam(name = "investor_id", required = false) Long investorId,
            @RequestParam(name = "status", required = false) String status) {

        List<PitchSlotDto> result = service.findAll(investorId, status).stream()
                .map(service::toDto)
                .collect(Collectors.toList());
        return ResponseEntity.ok(result);
    }

    // ─── Stats (custom action — must be defined before /{id}/) ───────────────

    @GetMapping({"/pitch-slots/stats", "/pitch-slots/stats/"})
    public ResponseEntity<Map<String, Long>> stats() {
        return ResponseEntity.ok(service.getStats());
    }

    // ─── Create ──────────────────────────────────────────────────────────────

    @PostMapping({"/pitch-slots", "/pitch-slots/"})
    public ResponseEntity<PitchSlotDto> create(
            @RequestBody PitchSlotDto dto,
            HttpServletRequest request) {

        PitchSlot saved = service.create(dto, SagaMeta.from(request));
        return ResponseEntity.status(HttpStatus.CREATED).body(service.toDto(saved));
    }

    // ─── Retrieve ────────────────────────────────────────────────────────────

    @GetMapping({"/pitch-slots/{id}", "/pitch-slots/{id}/"})
    public ResponseEntity<PitchSlotDto> retrieve(@PathVariable Long id) {
        return service.findById(id)
                .map(s -> ResponseEntity.ok(service.toDto(s)))
                .orElse(ResponseEntity.notFound().build());
    }

    // ─── Full Update (PUT) ────────────────────────────────────────────────────

    @PutMapping({"/pitch-slots/{id}", "/pitch-slots/{id}/"})
    public ResponseEntity<?> update(
            @PathVariable Long id,
            @RequestBody PitchSlotDto dto,
            HttpServletRequest request) {
        try {
            PitchSlot saved = service.update(id, dto, SagaMeta.from(request));
            return ResponseEntity.ok(service.toDto(saved));
        } catch (EntityNotFoundException e) {
            return ResponseEntity.notFound().build();
        }
    }

    // ─── Partial Update (PATCH) ───────────────────────────────────────────────

    @PatchMapping({"/pitch-slots/{id}", "/pitch-slots/{id}/"})
    public ResponseEntity<?> partialUpdate(
            @PathVariable Long id,
            @RequestBody PitchSlotDto dto,
            HttpServletRequest request) {
        try {
            PitchSlot saved = service.partialUpdate(id, dto, SagaMeta.from(request));
            return ResponseEntity.ok(service.toDto(saved));
        } catch (EntityNotFoundException e) {
            return ResponseEntity.notFound().build();
        }
    }

    // ─── Delete ──────────────────────────────────────────────────────────────

    @DeleteMapping({"/pitch-slots/{id}", "/pitch-slots/{id}/"})
    public ResponseEntity<Void> destroy(
            @PathVariable Long id,
            HttpServletRequest request) {
        try {
            service.delete(id, SagaMeta.from(request));
            return ResponseEntity.noContent().build();
        } catch (EntityNotFoundException e) {
            return ResponseEntity.notFound().build();
        }
    }

    // ─── Custom action: update_status ────────────────────────────────────────

    @PatchMapping({"/pitch-slots/{id}/update_status", "/pitch-slots/{id}/update_status/"})
    public ResponseEntity<?> updateStatus(
            @PathVariable Long id,
            @Valid @RequestBody PitchSlotStatusUpdateDto dto,
            HttpServletRequest request) {
        try {
            PitchSlot saved = service.updateStatus(id, dto.getStatus(), SagaMeta.from(request));
            return ResponseEntity.ok(Map.of(
                    "success", true,
                    "status", saved.getStatus().name()
            ));
        } catch (EntityNotFoundException e) {
            return ResponseEntity.notFound().build();
        } catch (IllegalArgumentException e) {
            return ResponseEntity.badRequest().body(Map.of("error", "Invalid status value"));
        }
    }
}
