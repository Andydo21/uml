package com.example.scheduling.controller;

import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

/**
 * Health check endpoint.
 * GET /health/ → {"status": "healthy", "service": "scheduling-service"}
 */
@RestController
public class HealthController {

    @GetMapping({"/health", "/health/"})
    public ResponseEntity<Map<String, String>> health() {
        return ResponseEntity.ok(Map.of(
                "status", "healthy",
                "service", "scheduling-service"
        ));
    }
}
