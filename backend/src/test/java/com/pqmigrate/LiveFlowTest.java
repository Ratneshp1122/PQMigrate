package com.pqmigrate;

import com.fasterxml.jackson.databind.*;
import com.pqmigrate.model.User;
import com.pqmigrate.repository.*;
import org.junit.jupiter.api.*;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.*;
import org.springframework.security.test.context.support.WithMockUser;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.user;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;
import static org.junit.jupiter.api.Assertions.*;
import java.util.Map;

@SpringBootTest(properties={"spring.datasource.url=jdbc:h2:mem:liveflow;DB_CLOSE_DELAY=-1",
    "spring.jpa.hibernate.ddl-auto=create-drop","jwt.secret=integration-test-secret-at-least-32-characters",
    "live.worker-token=integration-worker-token-at-least-32-characters"})
@ActiveProfiles("dev") @AutoConfigureMockMvc @WithMockUser(username="owner@example.test")
class LiveFlowTest {
    @Autowired MockMvc mvc;
    @Autowired ObjectMapper mapper;
    @Autowired ScanRecordRepository scans;
    @Autowired ScanEventRepository events;
    @Autowired FindingRepository findings;
    @Autowired UserRepository users;
    static final String TOKEN="integration-worker-token-at-least-32-characters";
    @BeforeEach void setup() {
        findings.deleteAll(); events.deleteAll(); scans.deleteAll(); users.deleteAll();
        users.save(User.builder().email("owner@example.test").passwordHash("unused").role("USER").build());
        users.save(User.builder().email("other@example.test").passwordHash("unused").role("USER").build());
    }
    long submit() throws Exception {
        return mapper.readTree(mvc.perform(post("/api/scans").contentType("application/json")
            .content("{\"targetId\":\"review-fixtures\"}")).andExpect(status().isAccepted()).andReturn()
            .getResponse().getContentAsString()).path("id").asLong();
    }
    JsonNode claim() throws Exception {
        return mapper.readTree(mvc.perform(post("/internal/worker/claim").header("X-Worker-Token",TOKEN)
            .contentType("application/json").content("{}")).andExpect(status().isOk()).andReturn().getResponse().getContentAsString());
    }
    String body(String attempt,boolean parserError) throws Exception {
        var report=mapper.readTree("""
        {"schema_version":"2.2","project_name":"fixture","files_scanned":1,"total_findings":1,"errors":[],
         "records":[{"finding":{"id":"f1","primitive_name":"RSA","location":{"file_path":"case.py","line_number":3},
          "detection_type":"linked_operation","role":"signature","operation":"sign","status":"quantum_vulnerable","confidence":"direct"},
          "plan":{"target_algorithm":"ML-DSA assessment","decision_trace":{"outcome":"recommend"}}}]}
        """);
        if(parserError)((com.fasterxml.jackson.databind.node.ArrayNode)report.path("errors")).add("bad.py: SyntaxError");
        return mapper.writeValueAsString(Map.of("attempt_id",attempt,"report",report,"provenance",Map.of("snapshot_sha256","test")));
    }
    @Test void durableClaimCannotBeAcquiredTwiceAndStaleAttemptCannotWrite() throws Exception {
        long id=submit(); var job=claim(); assertEquals(id,job.path("scan_id").asLong());
        assertTrue(claim().isEmpty());
        mvc.perform(post("/internal/worker/"+id+"/progress").header("X-Worker-Token",TOKEN)
            .contentType("application/json").content("{\"attempt_id\":\"wrong\",\"stage\":\"ANALYSING\"}"))
            .andExpect(status().isConflict());
    }
    @Test void realResultLifecycleIsIdempotentAndExportable() throws Exception {
        long id=submit(); String attempt=claim().path("attempt_id").asText();
        String result=body(attempt,false);
        for(int i=0;i<2;i++) mvc.perform(post("/internal/worker/"+id+"/complete").header("X-Worker-Token",TOKEN)
            .contentType("application/json").content(result)).andExpect(status().isOk());
        mvc.perform(get("/api/scans/"+id)).andExpect(jsonPath("$.scan.coverage.linked").value(1))
            .andExpect(jsonPath("$.scan.coverage.answered").value(1));
        mvc.perform(get("/api/dashboard/stats")).andExpect(jsonPath("$.linked").value(1));
        assertEquals(1,findings.findByScanId(id).size());
        mvc.perform(get("/api/scans/"+id)).andExpect(jsonPath("$.scan.status").value("COMPLETE"))
            .andExpect(jsonPath("$.scan.createdAt").value(org.hamcrest.Matchers.endsWith("Z")))
            .andExpect(jsonPath("$.report.records[0].finding.location.file_path").value("case.py"));
        mvc.perform(get("/api/scans/"+id+"/report")).andExpect(status().isOk()).andExpect(jsonPath("$.total_findings").value(1));
        assertEquals(64,scans.findById(id).orElseThrow().getReportSha256().length());
    }
    @Test void tenantCannotReadAnotherOwnersEvidenceOrMetrics() throws Exception {
        long id=submit();
        mvc.perform(get("/api/scans/"+id).with(user("other@example.test"))).andExpect(status().isNotFound());
        mvc.perform(get("/api/scans/"+id+"/report").with(user("other@example.test"))).andExpect(status().isNotFound());
        mvc.perform(get("/api/dashboard/stats").with(user("other@example.test"))).andExpect(jsonPath("$.totalScans").value(0));
        mvc.perform(get("/api/scans/"+id+"/events").with(user("other@example.test"))).andExpect(status().isNotFound());
    }
    @Test void invalidWorkerCredentialIsRejected() throws Exception {
        mvc.perform(post("/internal/worker/claim").header("X-Worker-Token","wrong").contentType("application/json").content("{}"))
            .andExpect(status().isUnauthorized());
    }
    @Test void malformedResultDoesNotBecomeSuccessful() throws Exception {
        long id=submit(); String attempt=claim().path("attempt_id").asText();
        mvc.perform(post("/internal/worker/"+id+"/complete").header("X-Worker-Token",TOKEN).contentType("application/json")
            .content(mapper.writeValueAsString(Map.of("attempt_id",attempt,"report",Map.of("records",java.util.List.of())))))
            .andExpect(status().isUnprocessableEntity());
        assertEquals("RUNNING",scans.findById(id).orElseThrow().getStatus()); assertEquals(0,findings.count());
    }
    @Test void parserFailuresArePartialAndPatchIsDisabled() throws Exception {
        long id=submit(); String attempt=claim().path("attempt_id").asText();
        mvc.perform(post("/internal/worker/"+id+"/complete").header("X-Worker-Token",TOKEN)
            .contentType("application/json").content(body(attempt,true))).andExpect(status().isOk());
        mvc.perform(get("/api/scans/"+id)).andExpect(jsonPath("$.scan.status").value("COMPLETE_WITH_ERRORS"));
        mvc.perform(post("/api/patch/"+id)).andExpect(status().isConflict());
    }
    @Test void cancellationPreventsLateResultAcceptance() throws Exception {
        long id=submit(); String attempt=claim().path("attempt_id").asText();
        mvc.perform(post("/api/scans/"+id+"/cancel")).andExpect(status().isOk());
        mvc.perform(post("/internal/worker/"+id+"/complete").header("X-Worker-Token",TOKEN)
            .contentType("application/json").content(body(attempt,false))).andExpect(status().isConflict());
        assertEquals(0,findings.count());
    }
    @Test void expiredLeaseCanBeReclaimedButOldWorkerCannotFinish() throws Exception {
        long id=submit(); String old=claim().path("attempt_id").asText();
        var scan=scans.findById(id).orElseThrow(); scan.setLeaseUntil(java.time.Instant.now().minusSeconds(1)); scans.save(scan);
        String next=claim().path("attempt_id").asText(); assertNotEquals(old,next);
        mvc.perform(post("/internal/worker/"+id+"/complete").header("X-Worker-Token",TOKEN)
            .contentType("application/json").content(body(old,false))).andExpect(status().isConflict());
    }
    @Test void completedStreamReplaysPersistedEvents() throws Exception {
        long id=submit(); String attempt=claim().path("attempt_id").asText();
        mvc.perform(post("/internal/worker/"+id+"/complete").header("X-Worker-Token",TOKEN)
            .contentType("application/json").content(body(attempt,false))).andExpect(status().isOk());
        MvcResult stream=mvc.perform(get("/api/scans/"+id+"/events")).andExpect(request().asyncStarted()).andReturn();
        stream.getAsyncResult(5000);
        mvc.perform(asyncDispatch(stream)).andExpect(status().isOk()).andExpect(content().string(org.hamcrest.Matchers.containsString("Canonical evidence accepted")));
    }
    @Test void loopbackBrowserOriginCanUseTheApiButOtherOriginsCannot() throws Exception {
        mvc.perform(options("/api/auth/login").header("Origin","http://127.0.0.1:5173")
            .header("Access-Control-Request-Method","POST").header("Access-Control-Request-Headers","content-type"))
            .andExpect(status().isOk()).andExpect(header().string("Access-Control-Allow-Origin","http://127.0.0.1:5173"));
        mvc.perform(options("/api/auth/login").header("Origin","https://untrusted.example")
            .header("Access-Control-Request-Method","POST")).andExpect(status().isForbidden());
        mvc.perform(options("/api/auth/login").header("Origin","http://127.0.0.1:5174")
            .header("Access-Control-Request-Method","POST")).andExpect(status().isOk());
    }
    @Test void repositorySubmissionIsNormalizedAndDeliveredToWorker() throws Exception {
        var result=mvc.perform(post("/api/scans").contentType("application/json")
            .content("{\"githubUrl\":\"golang-jwt/jwt\",\"ref\":\"main\"}"))
            .andExpect(status().isAccepted()).andExpect(jsonPath("$.targetId").value("repository"))
            .andExpect(jsonPath("$.githubUrl").value("https://github.com/golang-jwt/jwt.git")).andReturn();
        var job=claim(); assertEquals("https://github.com/golang-jwt/jwt.git",job.path("repository_url").asText());
        assertEquals("main",job.path("repository_ref").asText());
        assertTrue(mapper.readTree(result.getResponse().getContentAsString()).path("id").asLong()>0);
    }
    @Test void remoteSourcesRejectInternalEndpointsCredentialsAndOptionInjection() throws Exception {
        for(String url:java.util.List.of("http://127.0.0.1/private","https://169.254.169.254/a/b","file:///etc/passwd",
            "https://token@github.com/a/b","https://github.com/a/b/tree/main","https://github.com.evil.test/a/b")) {
            mvc.perform(post("/api/scans").contentType("application/json").content(mapper.writeValueAsString(Map.of("githubUrl",url))))
                .andExpect(status().isBadRequest());
        }
        mvc.perform(post("/api/scans").contentType("application/json").content("{\"githubUrl\":\"a/b\",\"ref\":\"--upload-pack=bad\"}"))
            .andExpect(status().isBadRequest());
        assertEquals(0,scans.count());
    }
    @Test void aRequestCannotCombineSnapshotAndRepository() throws Exception {
        mvc.perform(post("/api/scans").contentType("application/json")
            .content("{\"targetId\":\"review-fixtures\",\"githubUrl\":\"a/b\"}"))
            .andExpect(status().isBadRequest());
    }
}

