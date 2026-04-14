package com.example.scheduling.service;

import com.example.scheduling.dto.AvailabilityTemplateDto;
import com.example.scheduling.dto.SagaMeta;
import com.example.scheduling.model.AvailabilityTemplate;
import com.example.scheduling.model.PitchSlot;
import com.example.scheduling.model.SchedulingOutboxEvent;
import com.example.scheduling.repository.AvailabilityTemplateRepository;
import com.example.scheduling.repository.PitchSlotRepository;
import com.example.scheduling.repository.SchedulingOutboxEventRepository;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.persistence.EntityNotFoundException;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.LocalTime;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

/**
 * Business logic for AvailabilityTemplate.
 * Replicates Django's AvailabilityTemplateViewSet behavior:
 *   - CRUD with atomic Outbox event creation
 *   - Saga metadata propagation in outbox payload
 */
@Service
@RequiredArgsConstructor
@Slf4j
public class AvailabilityTemplateService {

    private final AvailabilityTemplateRepository templateRepository;
    private final PitchSlotRepository pitchSlotRepository;
    private final SchedulingOutboxEventRepository outboxRepository;
    private final ObjectMapper objectMapper;

    public List<AvailabilityTemplate> findAll() {
        return templateRepository.findAll();
    }

    public Optional<AvailabilityTemplate> findById(Long id) {
        return templateRepository.findById(id);
    }

    public List<AvailabilityTemplate> findByInvestorId(Long investorId) {
        return templateRepository.findByInvestorId(investorId);
    }

    @Transactional
    public AvailabilityTemplate create(AvailabilityTemplateDto dto, SagaMeta sagaMeta) {
        AvailabilityTemplate template = fromDto(dto);
        AvailabilityTemplate saved = templateRepository.save(template);
        saveOutboxEvent("availability_template_created", toPayload(saved), sagaMeta);
        generatePitchSlotsForTemplate(saved, 14);
        return saved;
    }

    @Transactional
    public AvailabilityTemplate update(Long id, AvailabilityTemplateDto dto, SagaMeta sagaMeta) {
        AvailabilityTemplate template = templateRepository.findById(id)
                .orElseThrow(() -> new EntityNotFoundException("AvailabilityTemplate not found: " + id));
        applyDto(template, dto, false);
        AvailabilityTemplate saved = templateRepository.save(template);
        saveOutboxEvent("availability_template_updated", toPayload(saved), sagaMeta);
        generatePitchSlotsForTemplate(saved, 14);
        return saved;
    }

    @Transactional
    public AvailabilityTemplate partialUpdate(Long id, AvailabilityTemplateDto dto, SagaMeta sagaMeta) {
        AvailabilityTemplate template = templateRepository.findById(id)
                .orElseThrow(() -> new EntityNotFoundException("AvailabilityTemplate not found: " + id));
        applyDto(template, dto, true);
        AvailabilityTemplate saved = templateRepository.save(template);
        saveOutboxEvent("availability_template_updated", toPayload(saved), sagaMeta);
        generatePitchSlotsForTemplate(saved, 14);
        return saved;
    }

    @Transactional
    public void delete(Long id, SagaMeta sagaMeta) {
        AvailabilityTemplate template = templateRepository.findById(id)
                .orElseThrow(() -> new EntityNotFoundException("AvailabilityTemplate not found: " + id));
        saveOutboxEvent("availability_template_deleted", Map.of("id", id), sagaMeta);
        templateRepository.delete(template);
    }

    // ─── Mapping helpers ─────────────────────────────────────────────────────

    private AvailabilityTemplate fromDto(AvailabilityTemplateDto dto) {
        AvailabilityTemplate t = new AvailabilityTemplate();
        t.setInvestorId(dto.getInvestorId());
        t.setDayOfWeek(dto.getDayOfWeek());
        t.setStartTime(dto.getStartTime());
        t.setEndTime(dto.getEndTime());
        t.setIsActive(dto.getIsActive() != null ? dto.getIsActive() : true);
        return t;
    }

    private void applyDto(AvailabilityTemplate t, AvailabilityTemplateDto dto, boolean partial) {
        if (!partial || dto.getInvestorId() != null)  t.setInvestorId(dto.getInvestorId());
        if (!partial || dto.getDayOfWeek() != null)   t.setDayOfWeek(dto.getDayOfWeek());
        if (!partial || dto.getStartTime() != null)   t.setStartTime(dto.getStartTime());
        if (!partial || dto.getEndTime() != null)     t.setEndTime(dto.getEndTime());
        if (!partial || dto.getIsActive() != null)    t.setIsActive(dto.getIsActive());
    }

    public AvailabilityTemplateDto toDto(AvailabilityTemplate t) {
        AvailabilityTemplateDto dto = new AvailabilityTemplateDto();
        dto.setId(t.getId());
        dto.setInvestorId(t.getInvestorId());
        dto.setDayOfWeek(t.getDayOfWeek());
        dto.setStartTime(t.getStartTime());
        dto.setEndTime(t.getEndTime());
        dto.setIsActive(t.getIsActive());
        dto.setCreatedAt(t.getCreatedAt());
        return dto;
    }

    private Map<String, Object> toPayload(AvailabilityTemplate t) {
        Map<String, Object> m = new HashMap<>();
        m.put("id", t.getId());
        m.put("investor_id", t.getInvestorId());
        m.put("day_of_week", t.getDayOfWeek());
        m.put("start_time", t.getStartTime() != null ? t.getStartTime().toString() : null);
        m.put("end_time", t.getEndTime() != null ? t.getEndTime().toString() : null);
        m.put("is_active", t.getIsActive());
        m.put("created_at", t.getCreatedAt() != null ? t.getCreatedAt().toString() : null);
        return m;
    }

    private void saveOutboxEvent(String eventType, Map<String, Object> payload, SagaMeta sagaMeta) {
        Map<String, Object> enriched = new HashMap<>(payload);
        sagaMeta.enrich(enriched);
        try {
            SchedulingOutboxEvent event = new SchedulingOutboxEvent();
            event.setEventType(eventType);
            event.setPayload(objectMapper.writeValueAsString(enriched));
            outboxRepository.save(event);
        } catch (Exception e) {
            log.error("Failed to save outbox event [{}]: {}", eventType, e.getMessage());
        }
    }

    private void generatePitchSlotsForTemplate(AvailabilityTemplate template, int horizonDays) {
        if (!Boolean.TRUE.equals(template.getIsActive())) {
            return;
        }

        Integer targetDayOfWeek = normalizeTemplateDayOfWeek(template.getDayOfWeek());
        if (targetDayOfWeek == null) {
            log.warn("Skipping slot generation for template {} due to invalid day_of_week={}",
                    template.getId(), template.getDayOfWeek());
            return;
        }

        LocalTime start = template.getStartTime();
        LocalTime end = template.getEndTime();
        if (start == null || end == null || !start.isBefore(end)) {
            log.warn("Skipping slot generation for template {} due to invalid time range {} - {}",
                    template.getId(), start, end);
            return;
        }

        int createdCount = 0;
        LocalDate today = LocalDate.now();
        for (int i = 0; i < horizonDays; i++) {
            LocalDate date = today.plusDays(i);
            if (date.getDayOfWeek().getValue() != targetDayOfWeek) {
                continue;
            }

            LocalDateTime cursor = date.atTime(start.withSecond(0).withNano(0));
            LocalDateTime rangeEnd = date.atTime(end.withSecond(0).withNano(0));
            while (cursor.isBefore(rangeEnd)) {
                LocalDateTime slotEnd = cursor.plusHours(1);
                if (slotEnd.isAfter(rangeEnd)) {
                    break;
                }

                boolean exists = pitchSlotRepository.existsByInvestorIdAndStartTimeAndEndTime(
                        template.getInvestorId(), cursor, slotEnd);
                if (!exists) {
                    PitchSlot slot = new PitchSlot();
                    slot.setInvestorId(template.getInvestorId());
                    slot.setStartTime(cursor);
                    slot.setEndTime(slotEnd);
                    slot.setStatus(PitchSlot.Status.AVAILABLE);
                    pitchSlotRepository.save(slot);
                    createdCount++;
                }
                cursor = slotEnd;
            }
        }

        if (createdCount > 0) {
            log.info("Generated {} pitch slots from availability template {}", createdCount, template.getId());
        }
    }

    private Integer normalizeTemplateDayOfWeek(Integer dayOfWeek) {
        if (dayOfWeek == null) return null;
        if (dayOfWeek >= 1 && dayOfWeek <= 7) {
            return dayOfWeek;
        }
        // Legacy mapping: 0=Monday..6=Sunday
        if (dayOfWeek >= 0 && dayOfWeek <= 6) {
            return dayOfWeek + 1;
        }
        return null;
    }
}
