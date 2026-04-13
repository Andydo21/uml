package com.example.scheduling.service;

import com.example.scheduling.dto.PitchSlotDto;
import com.example.scheduling.dto.SagaMeta;
import com.example.scheduling.model.PitchSlot;
import com.example.scheduling.model.SchedulingOutboxEvent;
import com.example.scheduling.repository.PitchSlotRepository;
import com.example.scheduling.repository.SchedulingOutboxEventRepository;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.persistence.EntityNotFoundException;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

/**
 * Business logic for PitchSlot.
 * Replicates Django's PitchSlotViewSet:
 *   - CRUD with outbox events
 *   - Filtering by investorId and status
 *   - Status update action
 *   - Stats aggregation
 */
@Service
@RequiredArgsConstructor
@Slf4j
public class PitchSlotService {

    private final PitchSlotRepository pitchSlotRepository;
    private final SchedulingOutboxEventRepository outboxRepository;
    private final ObjectMapper objectMapper;

    public List<PitchSlot> findAll(Long investorId, String status) {
        if (investorId != null && status != null) {
            return pitchSlotRepository.findByInvestorIdAndStatusOrderByStartTimeAsc(
                    investorId, PitchSlot.Status.valueOf(status));
        } else if (investorId != null) {
            return pitchSlotRepository.findByInvestorIdOrderByStartTimeAsc(investorId);
        } else if (status != null) {
            return pitchSlotRepository.findByStatusOrderByStartTimeAsc(PitchSlot.Status.valueOf(status));
        }
        return pitchSlotRepository.findAllByOrderByStartTimeAsc();
    }

    public Optional<PitchSlot> findById(Long id) {
        return pitchSlotRepository.findById(id);
    }

    @Transactional
    public PitchSlot create(PitchSlotDto dto, SagaMeta sagaMeta) {
        PitchSlot slot = fromDto(dto);
        PitchSlot saved = pitchSlotRepository.save(slot);
        saveOutboxEvent("pitch_slot_created", toPayload(saved), sagaMeta);
        return saved;
    }

    @Transactional
    public PitchSlot update(Long id, PitchSlotDto dto, SagaMeta sagaMeta) {
        PitchSlot slot = pitchSlotRepository.findById(id)
                .orElseThrow(() -> new EntityNotFoundException("PitchSlot not found: " + id));
        applyDto(slot, dto, false);
        PitchSlot saved = pitchSlotRepository.save(slot);
        saveOutboxEvent("pitch_slot_updated", toPayload(saved), sagaMeta);
        return saved;
    }

    @Transactional
    public PitchSlot partialUpdate(Long id, PitchSlotDto dto, SagaMeta sagaMeta) {
        PitchSlot slot = pitchSlotRepository.findById(id)
                .orElseThrow(() -> new EntityNotFoundException("PitchSlot not found: " + id));
        applyDto(slot, dto, true);
        PitchSlot saved = pitchSlotRepository.save(slot);
        saveOutboxEvent("pitch_slot_updated", toPayload(saved), sagaMeta);
        return saved;
    }

    @Transactional
    public void delete(Long id, SagaMeta sagaMeta) {
        PitchSlot slot = pitchSlotRepository.findById(id)
                .orElseThrow(() -> new EntityNotFoundException("PitchSlot not found: " + id));
        saveOutboxEvent("pitch_slot_deleted", Map.of("id", id), sagaMeta);
        pitchSlotRepository.delete(slot);
    }

    @Transactional
    public PitchSlot updateStatus(Long id, String newStatus, SagaMeta sagaMeta) {
        PitchSlot slot = pitchSlotRepository.findById(id)
                .orElseThrow(() -> new EntityNotFoundException("PitchSlot not found: " + id));
        slot.setStatus(PitchSlot.Status.valueOf(newStatus));
        PitchSlot saved = pitchSlotRepository.save(slot);
        saveOutboxEvent("pitch_slot_status_updated", toPayload(saved), sagaMeta);
        return saved;
    }

    public Map<String, Long> getStats() {
        long total = pitchSlotRepository.count();
        long booked = pitchSlotRepository.countByStatus(PitchSlot.Status.BOOKED);
        return Map.of(
                "total_slots", total,
                "booked_slots", booked,
                "available_slots", total - booked
        );
    }

    // ─── Mapping helpers ─────────────────────────────────────────────────────

    private PitchSlot fromDto(PitchSlotDto dto) {
        PitchSlot s = new PitchSlot();
        s.setInvestorId(dto.getInvestorId());
        s.setStartTime(dto.getStartTime());
        s.setEndTime(dto.getEndTime());
        if (dto.getStatus() != null) {
            s.setStatus(PitchSlot.Status.valueOf(dto.getStatus()));
        }
        return s;
    }

    private void applyDto(PitchSlot s, PitchSlotDto dto, boolean partial) {
        if (!partial || dto.getInvestorId() != null)  s.setInvestorId(dto.getInvestorId());
        if (!partial || dto.getStartTime() != null)   s.setStartTime(dto.getStartTime());
        if (!partial || dto.getEndTime() != null)     s.setEndTime(dto.getEndTime());
        if (dto.getStatus() != null)                   s.setStatus(PitchSlot.Status.valueOf(dto.getStatus()));
    }

    public PitchSlotDto toDto(PitchSlot s) {
        PitchSlotDto dto = new PitchSlotDto();
        dto.setId(s.getId());
        dto.setInvestorId(s.getInvestorId());
        dto.setStartTime(s.getStartTime());
        dto.setEndTime(s.getEndTime());
        dto.setStatus(s.getStatus() != null ? s.getStatus().name() : null);
        dto.setCreatedAt(s.getCreatedAt());
        dto.setUpdatedAt(s.getUpdatedAt());
        return dto;
    }

    private Map<String, Object> toPayload(PitchSlot s) {
        Map<String, Object> m = new HashMap<>();
        m.put("id", s.getId());
        m.put("investor_id", s.getInvestorId());
        m.put("start_time", s.getStartTime() != null ? s.getStartTime().toString() : null);
        m.put("end_time", s.getEndTime() != null ? s.getEndTime().toString() : null);
        m.put("status", s.getStatus() != null ? s.getStatus().name() : null);
        m.put("created_at", s.getCreatedAt() != null ? s.getCreatedAt().toString() : null);
        m.put("updated_at", s.getUpdatedAt() != null ? s.getUpdatedAt().toString() : null);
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
}
