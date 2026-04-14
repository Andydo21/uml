package com.example.scheduling.repository;

import com.example.scheduling.model.PitchSlot;
import jakarta.persistence.LockModeType;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;

public interface PitchSlotRepository extends JpaRepository<PitchSlot, Long> {

    List<PitchSlot> findByInvestorIdOrderByStartTimeAsc(Long investorId);

    List<PitchSlot> findByStatusOrderByStartTimeAsc(PitchSlot.Status status);

    List<PitchSlot> findByInvestorIdAndStatusOrderByStartTimeAsc(Long investorId, PitchSlot.Status status);

    boolean existsByInvestorIdAndStartTimeAndEndTime(Long investorId, LocalDateTime startTime, LocalDateTime endTime);

    List<PitchSlot> findAllByOrderByStartTimeAsc();

    long countByStatus(PitchSlot.Status status);

    /** SELECT FOR UPDATE - used in Saga compensation to prevent race conditions */
    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("SELECT s FROM PitchSlot s WHERE s.id = :id")
    Optional<PitchSlot> findByIdWithLock(@Param("id") Long id);
}
