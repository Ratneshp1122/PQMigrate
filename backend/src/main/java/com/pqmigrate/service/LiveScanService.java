package com.pqmigrate.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.pqmigrate.model.*;
import com.pqmigrate.repository.*;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.data.domain.PageRequest;
import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;
import java.time.Instant;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;

@Service @RequiredArgsConstructor
public class LiveScanService {
    private final ScanRecordRepository scans;
    private final FindingRepository findings;
    private final ScanEventRepository events;
    private final TargetCatalog targets;
    private final ObjectMapper mapper;
    private static final Set<String> STAGES=Set.of("ACQUIRING","ANALYSING","PLANNING","REPORTING");

    @Transactional
    public ScanRecord submit(String targetId,Long owner) {
        return submit(targetId,null,null,owner);
    }

    @Transactional
    public ScanRecord submit(String targetId,String repositoryUrl,String ref,Long owner) {
        boolean remote=repositoryUrl!=null && !repositoryUrl.isBlank();
        if(remote && !targets.allowsRemote()) throw new ResponseStatusException(HttpStatus.FORBIDDEN,"Private catalog only");
        if(remote && targetId!=null && !targetId.isBlank()) throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Choose one source type");
        String url=remote?RepositorySource.normalize(repositoryUrl):"snapshot:"+targetId;
        String sourceRef=remote?RepositorySource.ref(ref):"";
        String name=remote?url.substring(url.lastIndexOf('/')+1,url.length()-4):targets.require(targetId,owner).get("name");
        long pending=scans.findByUserIdOrderByCreatedAtDesc(owner).stream()
            .filter(s->Set.of("QUEUED","RUNNING").contains(s.getStatus())).count();
        if(pending>=5) throw new ResponseStatusException(HttpStatus.TOO_MANY_REQUESTS,"Five outstanding scans allowed per user");
        ScanRecord scan=scans.save(ScanRecord.builder().userId(owner).targetId(remote?"repository":targetId).sourceRef(sourceRef)
            .projectName(name).githubUrl(url).status("QUEUED").stage("QUEUED").build());
        event(scan,"Scan recorded in durable queue");
        return scan;
    }

    @Transactional
    public Map<String,Object> claim(Long requestedId) {
        ScanRecord scan;
        if(requestedId==null) {
            var available=scans.claimable(Instant.now(),PageRequest.of(0,1));
            if(available.isEmpty()) return Map.of();
            scan=available.getFirst();
        } else {
            scan=scans.locked(requestedId).orElseThrow(()->new ResponseStatusException(HttpStatus.NOT_FOUND));
            if(!"QUEUED".equals(scan.getStatus()) && !("RUNNING".equals(scan.getStatus()) && scan.getLeaseUntil().isBefore(Instant.now()))) return Map.of();
        }
        if(scan.getAttempts()>=3) {
            scan.setStatus("FAILED"); scan.setStage("FAILED"); scan.setFailureReason("Worker lease expired after three attempts");
            scan.setCompletedAt(Instant.now()); event(scan,"Retry limit reached"); return Map.of();
        }
        scan.setAttempts(scan.getAttempts()+1); scan.setAttemptId(UUID.randomUUID().toString());
        scan.setStatus("RUNNING"); scan.setStage("ACQUIRING");
        scan.setProgressFiles(0); scan.setProgressFindings(0);
        scan.setLeaseUntil(Instant.now().plusSeconds(90)); event(scan,"Worker acquired attempt "+scan.getAttempts());
        Map<String,Object> job=new LinkedHashMap<>();
        job.put("schema_version","1"); job.put("scan_id",scan.getId()); job.put("attempt_id",scan.getAttemptId());
        job.put("target_id",scan.getTargetId());
        job.put("owner_id",scan.getUserId());
        if("repository".equals(scan.getTargetId())) {
            job.put("repository_url",scan.getGithubUrl()); job.put("repository_ref",scan.getSourceRef()==null?"":scan.getSourceRef());
        }
        return job;
    }

    private ScanRecord attempt(Long id,String attempt) {
        var scan=scans.locked(id).orElseThrow(()->new ResponseStatusException(HttpStatus.NOT_FOUND));
        if(!"RUNNING".equals(scan.getStatus()) || !Objects.equals(scan.getAttemptId(),attempt)
            || scan.getLeaseUntil().isBefore(Instant.now()))
            throw new ResponseStatusException(HttpStatus.CONFLICT,"Stale or terminal scan attempt");
        return scan;
    }

    @Transactional
    public void progress(Long id,JsonNode body) {
        var scan=attempt(id,body.path("attempt_id").asText());
        String stage=body.path("stage").asText(scan.getStage());
        if(!STAGES.contains(stage)) throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Invalid stage");
        int files=body.path("files").asInt(scan.getProgressFiles());
        int hits=body.path("findings").asInt(scan.getProgressFindings());
        boolean changed=!stage.equals(scan.getStage()) || files!=scan.getProgressFiles() || hits!=scan.getProgressFindings();
        scan.setStage(stage); scan.setProgressFiles(Math.max(scan.getProgressFiles(),files));
        scan.setProgressFindings(Math.max(scan.getProgressFindings(),hits));
        scan.setLeaseUntil(Instant.now().plusSeconds(90));
        if(changed) event(scan,"Worker progress");
    }

    @Transactional
    public void complete(Long id,JsonNode body) throws Exception {
        var existing=scans.locked(id).orElseThrow(()->new ResponseStatusException(HttpStatus.NOT_FOUND));
        String attemptId=body.path("attempt_id").asText();
        // Repeated delivery after a lost response is successful, without inserting findings twice.
        if(Set.of("COMPLETE","COMPLETE_WITH_ERRORS").contains(existing.getStatus()) && Objects.equals(existing.getAttemptId(),attemptId)) return;
        var scan=attempt(id,attemptId);
        JsonNode report=body.path("report");
        if(!"2.2".equals(report.path("schema_version").asText()) || !report.path("records").isArray()
            || !report.path("errors").isArray() || !report.path("files_scanned").canConvertToInt()
            || report.path("files_scanned").asInt()<0 || report.path("total_findings").asInt(-1)!=report.path("records").size())
            throw new ResponseStatusException(HttpStatus.UNPROCESSABLE_ENTITY,"Invalid canonical scanner report");
        String json=mapper.writeValueAsString(report);
        if(json.getBytes(StandardCharsets.UTF_8).length>16_000_000) throw new ResponseStatusException(HttpStatus.PAYLOAD_TOO_LARGE);
        List<Finding> rows=new ArrayList<>();
        for(JsonNode record:report.path("records")) {
            JsonNode f=record.path("finding"), p=record.path("plan"), loc=f.path("location");
            if(!f.isObject() || !loc.isObject() || f.path("id").asText().isBlank() || loc.path("line_number").asInt()<1)
                throw new ResponseStatusException(HttpStatus.UNPROCESSABLE_ENTITY,"Invalid finding location or identity");
            rows.add(Finding.builder().scanId(id).primitiveName(f.path("primitive_name").asText())
                .filePath(loc.path("file_path").asText()).lineNumber(loc.path("line_number").asInt())
                .role(f.path("role").asText()).operation(f.path("operation").asText())
                .status(f.path("status").asText()).confidence(f.path("confidence").asText())
                .detectionType(f.path("detection_type").asText()).targetAlgorithm(p.path("target_algorithm").asText())
                .targetStandard(p.path("target_standard").asText()).patchAvailable(false)
                .requiresManualIntervention(p.path("requires_manual_intervention").asBoolean(true))
                .interventionReason(p.path("intervention_reason").asText("")).build());
        }
        findings.saveAll(rows);
        scan.setReportJson(json); scan.setProvenanceJson(mapper.writeValueAsString(body.path("provenance")));
        scan.setSarifJson(body.path("exports").has("sarif")?mapper.writeValueAsString(body.path("exports").path("sarif")):null);
        scan.setCbomJson(body.path("exports").has("cbom")?mapper.writeValueAsString(body.path("exports").path("cbom")):null);
        scan.setReportSha256(HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(json.getBytes(StandardCharsets.UTF_8))));
        scan.setFilesScanned(report.path("files_scanned").asInt()); scan.setTotalFindings(rows.size());
        scan.setProgressFiles(scan.getFilesScanned()); scan.setProgressFindings(rows.size());
        scan.setStatus(report.path("errors").isEmpty()?"COMPLETE":"COMPLETE_WITH_ERRORS");
        scan.setStage(scan.getStatus()); scan.setCompletedAt(Instant.now()); event(scan,"Canonical evidence accepted");
    }

    @Transactional
    public void fail(Long id,JsonNode body) {
        var scan=attempt(id,body.path("attempt_id").asText());
        scan.setStatus("FAILED"); scan.setStage("FAILED");
        scan.setFailureReason(body.path("reason").asText("Worker failed").substring(0,Math.min(1500,body.path("reason").asText("Worker failed").length())));
        scan.setCompletedAt(Instant.now()); event(scan,"Worker reported failure");
    }

    @Transactional
    public void cancel(Long id,Long owner) {
        var scan=scans.locked(id).filter(s->s.getUserId().equals(owner))
            .orElseThrow(()->new ResponseStatusException(HttpStatus.NOT_FOUND));
        if(Set.of("QUEUED","RUNNING").contains(scan.getStatus())) {
            scan.setStatus("CANCELLED"); scan.setStage("CANCELLED"); scan.setCompletedAt(Instant.now());
            event(scan,"Cancelled by owner");
        }
    }
    private void event(ScanRecord scan,String message) {
        events.save(ScanEvent.builder().scanId(scan.getId()).stage(scan.getStage()).files(scan.getProgressFiles())
            .findings(scan.getProgressFindings()).message(message).timestamp(Instant.now()).build());
    }
}

