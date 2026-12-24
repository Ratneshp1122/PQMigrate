package com.pqmigrate.controller;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.pqmigrate.dto.ScanRequest;
import com.pqmigrate.model.ScanRecord;
import com.pqmigrate.repository.*;
import com.pqmigrate.service.*;
import lombok.RequiredArgsConstructor;
import org.springframework.http.*;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;
import org.springframework.data.domain.PageRequest;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import jakarta.annotation.PreDestroy;

@RestController @RequestMapping("/api/scans") @RequiredArgsConstructor
public class ScanController {
    private final LiveScanService live;
    private final ScanService scans;
    private final FindingRepository findings;
    private final UserRepository users;
    private final ScanEventRepository events;
    private final TargetCatalog targets;
    private final ObjectMapper mapper;
    private final ScheduledExecutorService streams=Executors.newScheduledThreadPool(2);
    @PreDestroy void close(){ streams.shutdownNow(); }

    @PostMapping public ResponseEntity<ScanRecord> start(@RequestBody ScanRequest request,Authentication auth) {
        return ResponseEntity.accepted().body(live.submit(request.getTargetId(),request.getGithubUrl(),request.getRef(),owner(auth)));
    }
    @GetMapping("/targets") public Object targets(Authentication auth) { return targets.list(owner(auth)); }
    @GetMapping public Object all(Authentication auth) { return scans.getAllScans(owner(auth)).stream().map(this::summary).toList(); }
    @GetMapping("/{id}") public Object get(@PathVariable Long id,Authentication auth) throws Exception {
        var scan=scans.getScanById(id,owner(auth));
        return Map.of("scan",summary(scan),"findings",findings.findByScanId(id),
            "report",scan.getReportJson()==null?Map.of():mapper.readTree(scan.getReportJson()),
            "provenance",scan.getProvenanceJson()==null?Map.of():mapper.readTree(scan.getProvenanceJson()));
    }
    @PostMapping("/{id}/cancel") public void cancel(@PathVariable Long id,Authentication auth) { live.cancel(id,owner(auth)); }

    @GetMapping("/{id}/report") public ResponseEntity<String> report(@PathVariable Long id,
            @RequestParam(defaultValue="json") String format,Authentication auth) {
        var scan=scans.getScanById(id,owner(auth));
        String content=switch(format) { case "json"->scan.getReportJson(); case "sarif"->scan.getSarifJson(); case "cbom"->scan.getCbomJson();
            default->throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Unknown report format"); };
        if(content==null) throw new ResponseStatusException(HttpStatus.CONFLICT,"Report not available");
        return ResponseEntity.ok().contentType(MediaType.APPLICATION_JSON)
            .header(HttpHeaders.CONTENT_DISPOSITION,"attachment; filename=scan-"+id+"."+format+".json").body(content);
    }

    @GetMapping(value="/{id}/events",produces=MediaType.TEXT_EVENT_STREAM_VALUE)
    public SseEmitter stream(@PathVariable Long id,@RequestParam(defaultValue="0") Long after,Authentication auth) {
        Long userId=owner(auth); scans.getScanById(id,userId);
        SseEmitter emitter=new SseEmitter(60_000L);
        AtomicLong cursor=new AtomicLong(Math.max(0,after));
        AtomicReference<ScheduledFuture<?>> task=new AtomicReference<>();
        Runnable cleanup=()->{ var job=task.get(); if(job!=null) job.cancel(false); };
        emitter.onCompletion(cleanup); emitter.onTimeout(cleanup); emitter.onError(e->cleanup.run());
        task.set(streams.scheduleAtFixedRate(()->{
            try {
                var page=events.findByScanIdAndIdGreaterThanOrderByIdAsc(id,cursor.get(),PageRequest.of(0,200));
                for(var event:page) {
                    emitter.send(SseEmitter.event().id(event.getId().toString()).name("progress").data(event)); cursor.set(event.getId());
                }
                var scan=scans.getScanById(id,userId);
                if(!Set.of("QUEUED","RUNNING").contains(scan.getStatus()) && page.size()<200) {
                    emitter.send(SseEmitter.event().name("finished").data(summary(scan))); emitter.complete(); cleanup.run();
                } else emitter.send(SseEmitter.event().comment("heartbeat"));
            } catch(Exception e) { emitter.completeWithError(e); cleanup.run(); }
        },100,1000,TimeUnit.MILLISECONDS));
        return emitter;
    }
    private Map<String,Object> summary(ScanRecord s) {
        Map<String,Object> out=new LinkedHashMap<>();
        out.put("id",s.getId()); out.put("projectName",s.getProjectName()); out.put("githubUrl",s.getGithubUrl());
        out.put("status",s.getStatus()); out.put("stage",s.getStage()); out.put("targetId",s.getTargetId());
        out.put("sourceRef",s.getSourceRef());
        if (s.getReportJson() != null) {
            try {
                int inventory=0, configurations=0, linked=0, answered=0, candidates=0;
                for (var record : mapper.readTree(s.getReportJson()).path("records")) {
                    var finding = record.path("finding");
                    switch (finding.path("detection_type").asText()) {
                        case "import_lead" -> inventory++;
                        case "linked_operation" -> {
                            if ("configure".equals(finding.path("operation").asText())) { configurations++; break; }
                            linked++;
                            String role = finding.path("role").asText("unknown");
                            if (!role.isBlank() && !"unknown".equals(role)) answered++;
                        }
                        default -> candidates++;
                    }
                }
                out.put("coverage",Map.of("inventory",inventory,"linked",linked,
                    "answered",answered,"candidates",candidates,"configurations",configurations));
            } catch (com.fasterxml.jackson.core.JsonProcessingException e) {
                throw new IllegalStateException("Unreadable report",e);
            }
        }
        out.put("filesScanned",s.getFilesScanned()); out.put("totalFindings",s.getTotalFindings());
        out.put("progressFiles",s.getProgressFiles()); out.put("progressFindings",s.getProgressFindings());
        out.put("attempts",s.getAttempts()); out.put("createdAt",s.getCreatedAt()); out.put("completedAt",s.getCompletedAt());
        out.put("failureReason",s.getFailureReason()); out.put("reportSha256",s.getReportSha256()); return out;
    }
    private Long owner(Authentication auth) {
        if(auth==null) throw new ResponseStatusException(HttpStatus.UNAUTHORIZED);
        return users.findByEmail(auth.getName()).orElseThrow(()->new ResponseStatusException(HttpStatus.UNAUTHORIZED)).getId();
    }
}
