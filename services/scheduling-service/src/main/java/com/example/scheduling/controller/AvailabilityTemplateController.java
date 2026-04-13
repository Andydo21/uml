package com.example.scheduling.controller;

import com.example.scheduling.dto.AvailabilityTemplateDto;
import com.example.scheduling.dto.SagaMeta;
import com.example.scheduling.model.AvailabilityTemplate;
import com.example.scheduling.service.AvailabilityTemplateService;
import jakarta.persistence.EntityNotFoundException;
import jakarta.servlet.http.HttpServletRequest;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

/**
 * REST controller for AvailabilityTemplate.
 *
 * Replicates Django DRF Router URL patterns for AvailabilityTemplateViewSet:
 *   GET    /availability-templates/
 *   POST   /availability-templates/
 *   GET    /availability-templates/{id}/
 *   PUT    /availability-templates/{id}/
 *   PATCH  /availability-templates/{id}/
 *   DELETE /availability-templates/{id}/
 *   GET    /availability-templates/by_investor/?investor_id=X
 *
 * Both with and without trailing slash are mapped for Django compatibility.
 */
@RestController
@RequiredArgsConstructor
public class AvailabilityTemplateController {

    private final AvailabilityTemplateService service;

    // ─── List ────────────────────────────────────────────────────────────────

    @GetMapping({"/availability-templates", "/availability-templates/"})
    public ResponseEntity<List<AvailabilityTemplateDto>> list() {
        List<AvailabilityTemplateDto> result = service.findAll().stream()
                .map(service::toDto)
                .collect(Collectors.toList());
        return ResponseEntity.ok(result);
    }

    // ─── Create ──────────────────────────────────────────────────────────────

    @PostMapping({"/availability-templates", "/availability-templates/"})
    public ResponseEntity<AvailabilityTemplateDto> create(
            @RequestBody AvailabilityTemplateDto dto,
            HttpServletRequest request) {

        AvailabilityTemplate saved = service.create(dto, SagaMeta.from(request));
        return ResponseEntity.status(HttpStatus.CREATED).body(service.toDto(saved));
    }

    // ─── Retrieve ────────────────────────────────────────────────────────────

    @GetMapping({"/availability-templates/{id}", "/availability-templates/{id}/"})
    public ResponseEntity<AvailabilityTemplateDto> retrieve(@PathVariable Long id) {
        return service.findById(id)
                .map(t -> ResponseEntity.ok(service.toDto(t)))
                .orElse(ResponseEntity.notFound().build());
    }

    // ─── Full Update (PUT) ────────────────────────────────────────────────────

    @PutMapping({"/availability-templates/{id}", "/availability-templates/{id}/"})
    public ResponseEntity<?> update(
            @PathVariable Long id,
            @RequestBody AvailabilityTemplateDto dto,
            HttpServletRequest request) {
        try {
            AvailabilityTemplate saved = service.update(id, dto, SagaMeta.from(request));
            return ResponseEntity.ok(service.toDto(saved));
        } catch (EntityNotFoundException e) {
            return ResponseEntity.notFound().build();
        }
    }

    // ─── Partial Update (PATCH) ───────────────────────────────────────────────

    @PatchMapping({"/availability-templates/{id}", "/availability-templates/{id}/"})
    public ResponseEntity<?> partialUpdate(
            @PathVariable Long id,
            @RequestBody AvailabilityTemplateDto dto,
            HttpServletRequest request) {
        try {
            AvailabilityTemplate saved = service.partialUpdate(id, dto, SagaMeta.from(request));
            return ResponseEntity.ok(service.toDto(saved));
        } catch (EntityNotFoundException e) {
            return ResponseEntity.notFound().build();
        }
    }

    // ─── Delete ──────────────────────────────────────────────────────────────

    @DeleteMapping({"/availability-templates/{id}", "/availability-templates/{id}/"})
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

    // ─── Custom action: by_investor ───────────────────────────────────────────

    @GetMapping({"/availability-templates/by_investor", "/availability-templates/by_investor/"})
    public ResponseEntity<?> byInvestor(@RequestParam(name = "investor_id", required = false) Long investorId) {
        if (investorId == null) {
            return ResponseEntity.badRequest().body(Map.of("error", "investor_id is required"));
        }
        List<AvailabilityTemplateDto> result = service.findByInvestorId(investorId).stream()
                .map(service::toDto)
                .collect(Collectors.toList());
        return ResponseEntity.ok(result);
    }
}
