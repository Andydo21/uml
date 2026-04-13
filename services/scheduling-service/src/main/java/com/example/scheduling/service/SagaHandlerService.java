package com.example.scheduling.service;

import com.example.scheduling.model.PitchSlot;
import com.example.scheduling.model.SchedulingOutboxEvent;
import com.example.scheduling.repository.PitchSlotRepository;
import com.example.scheduling.repository.SchedulingOutboxEventRepository;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.Map;

/**
 * Handles Saga orchestration events consumed from Kafka.
 * Equivalent to Django's run_kafka_consumer management command handlers:
 *   - handle_booking_initiated
 *   - handle_compensation
 *
 * Separated into its own @Service so that @Transactional proxy works correctly
 * when called from the @KafkaListener in KafkaConsumerService.
 */
@Service
@RequiredArgsConstructor
@Slf4j
public class SagaHandlerService {

    private final PitchSlotRepository pitchSlotRepository;
    private final SchedulingOutboxEventRepository outboxRepository;
    private final ObjectMapper objectMapper;

    /**
     * Handles 'pitch_booking_initiated' — reserve a slot (SELECT FOR UPDATE).
     * On success: emits 'slot_confirmed'.
     * On failure: emits 'slot_failed'.
     */
    @Transactional
    public void handleBookingInitiated(JsonNode data) {
        Long slotId = data.path("pitch_slot_id").asLong();
        Long bookingId = data.path("id").asLong();

        log.info("[SAGA] Received booking request for Booking #{}, Slot #{}", bookingId, slotId);

        // SELECT FOR UPDATE — prevents race conditions (same as Django select_for_update())
        PitchSlot slot = pitchSlotRepository.findByIdWithLock(slotId).orElse(null);

        if (slot == null) {
            saveOutboxEvent("slot_failed", Map.of(
                    "booking_id", bookingId,
                    "reason", "Slot not found"));
            log.error("[SAGA] ❌ Slot #{} not found", slotId);
            return;
        }

        if (slot.getStatus() == PitchSlot.Status.AVAILABLE) {
            slot.setStatus(PitchSlot.Status.BOOKED);
            pitchSlotRepository.save(slot);

            saveOutboxEvent("slot_confirmed", Map.of(
                    "booking_id", bookingId,
                    "pitch_slot_id", slotId,
                    "investor_id", slot.getInvestorId()));

            log.info("[SAGA] ✅ Slot #{} booked successfully for Booking #{}", slotId, bookingId);
        } else {
            saveOutboxEvent("slot_failed", Map.of(
                    "booking_id", bookingId,
                    "reason", "Slot is no longer available"));

            log.warn("[SAGA] ❌ Slot #{} is not AVAILABLE (current status: {})", slotId, slot.getStatus());
        }
    }

    /**
     * Handles 'meeting_failed' — compensating transaction: release the slot.
     * Equivalent to Django's handle_compensation.
     */
    @Transactional
    public void handleCompensation(JsonNode data) {
        Long slotId = data.path("pitch_slot_id").asLong();
        Long bookingId = data.path("booking_id").asLong();

        log.warn("[SAGA-COMPENSATION] Meeting failed for Booking #{}. Releasing Slot #{}", bookingId, slotId);

        pitchSlotRepository.findByIdWithLock(slotId).ifPresentOrElse(slot -> {
            if (slot.getStatus() == PitchSlot.Status.BOOKED) {
                slot.setStatus(PitchSlot.Status.AVAILABLE);
                pitchSlotRepository.save(slot);
                log.info("[SAGA-COMPENSATION] ✅ Slot #{} released successfully", slotId);
            } else {
                log.info("[SAGA-COMPENSATION] Slot #{} is already {} — no action needed", slotId, slot.getStatus());
            }
        }, () -> log.error("[SAGA-COMPENSATION] Cannot release non-existent Slot #{}", slotId));
    }

    private void saveOutboxEvent(String eventType, Map<String, Object> payload) {
        try {
            SchedulingOutboxEvent event = new SchedulingOutboxEvent();
            event.setEventType(eventType);
            event.setPayload(objectMapper.writeValueAsString(payload));
            outboxRepository.save(event);
        } catch (Exception e) {
            log.error("Failed to save outbox event [{}]: {}", eventType, e.getMessage());
        }
    }
}
