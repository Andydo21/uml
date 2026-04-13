package com.example.scheduling.filter;

import com.example.scheduling.model.SchedulingIdempotencyRecord;
import com.example.scheduling.service.IdempotencyService;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ReadListener;
import jakarta.servlet.ServletException;
import jakarta.servlet.ServletInputStream;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletRequestWrapper;
import jakarta.servlet.http.HttpServletResponse;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.core.annotation.Order;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;
import org.springframework.web.util.ContentCachingResponseWrapper;

import java.io.BufferedReader;
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.Optional;
import java.util.Set;

/**
 * DB-backed idempotency filter.
 * Equivalent to Django's IdempotencyMiddleware + view-level _get_replayed_response.
 *
 * On mutating requests (POST/PUT/PATCH/DELETE) with an Idempotency-Key header:
 *   1. Computes SHA-256(method:path:body)
 *   2. Checks scheduling_idempotency_records
 *      - Same hash → replay cached response (200/201/etc.)
 *      - Different hash → 409 Conflict
 *      - Not found → process normally, then save to DB
 */
@Component
@Order(1)
@RequiredArgsConstructor
@Slf4j
public class IdempotencyFilter extends OncePerRequestFilter {

    private static final Set<String> READ_METHODS = Set.of("GET", "HEAD", "OPTIONS");

    private final IdempotencyService idempotencyService;

    @Override
    protected boolean shouldNotFilter(HttpServletRequest request) {
        return READ_METHODS.contains(request.getMethod().toUpperCase());
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request,
                                    HttpServletResponse response,
                                    FilterChain chain) throws ServletException, IOException {

        String idempotencyKey = request.getHeader("Idempotency-Key");
        if (idempotencyKey == null || idempotencyKey.isBlank()) {
            chain.doFilter(request, response);
            return;
        }

        // Cache the request body so it can be read multiple times
        byte[] bodyBytes = request.getInputStream().readAllBytes();
        String bodyStr = new String(bodyBytes, StandardCharsets.UTF_8);
        String hash = idempotencyService.computeHash(
                request.getMethod() + ":" + request.getRequestURI() + ":" + bodyStr);

        Optional<SchedulingIdempotencyRecord> existing = idempotencyService.findByKey(idempotencyKey);

        if (existing.isPresent()) {
            SchedulingIdempotencyRecord record = existing.get();

            if (!record.getRequestHash().equals(hash)) {
                // Different request → 409 Conflict
                response.setStatus(HttpServletResponse.SC_CONFLICT);
                response.setContentType(MediaType.APPLICATION_JSON_VALUE);
                response.getWriter().write(
                        "{\"error\":\"Idempotency key already used with different payload\"}");
                return;
            }

            // Same request → replay cached response
            log.debug("Replaying idempotent response for key: {}", idempotencyKey);
            response.setStatus(record.getResponseStatus());
            response.setContentType(MediaType.APPLICATION_JSON_VALUE);
            response.getWriter().write(
                    record.getResponseBody() != null ? record.getResponseBody() : "{}");
            return;
        }

        // New request: wrap request/response to capture body
        HttpServletRequest wrappedRequest = new BufferedBodyRequestWrapper(request, bodyBytes);
        ContentCachingResponseWrapper wrappedResponse = new ContentCachingResponseWrapper(response);

        chain.doFilter(wrappedRequest, wrappedResponse);

        // Persist record for non-5xx responses
        if (wrappedResponse.getStatus() < 500) {
            String responseBody = new String(
                    wrappedResponse.getContentAsByteArray(), StandardCharsets.UTF_8);
            try {
                idempotencyService.saveRecord(
                        idempotencyKey,
                        request.getRequestURI(),
                        hash,
                        wrappedResponse.getStatus(),
                        responseBody);
            } catch (Exception e) {
                log.error("Failed to save idempotency record: {}", e.getMessage());
            }
        }

        wrappedResponse.copyBodyToResponse();
    }

    // ─── Request wrapper that re-serves the cached body bytes ────────────────

    private static class BufferedBodyRequestWrapper extends HttpServletRequestWrapper {
        private final byte[] body;

        public BufferedBodyRequestWrapper(HttpServletRequest request, byte[] body) {
            super(request);
            this.body = body;
        }

        @Override
        public ServletInputStream getInputStream() {
            ByteArrayInputStream bais = new ByteArrayInputStream(body);
            return new ServletInputStream() {
                @Override public boolean isFinished()  { return bais.available() == 0; }
                @Override public boolean isReady()     { return true; }
                @Override public void setReadListener(ReadListener l) {}
                @Override public int read()            { return bais.read(); }
            };
        }

        @Override
        public BufferedReader getReader() {
            return new BufferedReader(
                    new InputStreamReader(new ByteArrayInputStream(body), StandardCharsets.UTF_8));
        }
    }
}
