package com.example.scheduling.repository;

import com.example.scheduling.model.AvailabilityTemplate;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface AvailabilityTemplateRepository extends JpaRepository<AvailabilityTemplate, Long> {

    List<AvailabilityTemplate> findByInvestorId(Long investorId);
}
