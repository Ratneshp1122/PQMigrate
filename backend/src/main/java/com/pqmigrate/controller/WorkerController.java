package com.pqmigrate.controller;

import com.fasterxml.jackson.databind.JsonNode;
import com.pqmigrate.service.LiveScanService;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.HttpStatus;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.Map;

@RestController @RequestMapping("/internal/worker") @RequiredArgsConstructor
public class WorkerController {
    private final LiveScanService live;
    @Value("${live.worker-token}") private String token;
    private void authorize(String supplied) {
        if(token.length()<32 || !MessageDigest.isEqual(token.getBytes(StandardCharsets.UTF_8),supplied.getBytes(StandardCharsets.UTF_8)))
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED);
    }
    @PostMapping("/claim") public Map<String,Object> claim(@RequestHeader("X-Worker-Token") String supplied,
            @RequestBody(required=false) JsonNode body) {
        authorize(supplied); return live.claim(body!=null && body.has("scan_id")?body.get("scan_id").asLong():null);
    }
    @PostMapping("/{id}/progress") public void progress(@RequestHeader("X-Worker-Token") String supplied,@PathVariable Long id,@RequestBody JsonNode body) {
        authorize(supplied); live.progress(id,body);
    }
    @PostMapping("/{id}/complete") public void complete(@RequestHeader("X-Worker-Token") String supplied,@PathVariable Long id,@RequestBody JsonNode body) throws Exception {
        authorize(supplied); live.complete(id,body);
    }
    @PostMapping("/{id}/fail") public void fail(@RequestHeader("X-Worker-Token") String supplied,@PathVariable Long id,@RequestBody JsonNode body) {
        authorize(supplied); live.fail(id,body);
    }
}
