package com.pqmigrate.service;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.pqmigrate.dto.DashboardStats;
import com.pqmigrate.model.ScanRecord;
import com.pqmigrate.repository.ScanRecordRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import java.util.*;
@Service @RequiredArgsConstructor
public class DashboardService {
    private final ScanRecordRepository scans;
    private final ObjectMapper mapper;
    public DashboardStats getStats(Long owner) {
        var owned=scans.findByUserIdOrderByCreatedAtDesc(owner);
        long inventory=0, candidates=0, linked=0, answered=0;
        long total=0, unknown=0, abstain=0, recommend=0;
        Map<String,Long> primitives=new TreeMap<>(), roles=new TreeMap<>();
        for(var scan:owned) {
            if(scan.getReportJson()==null) continue;
            try {
                var report=mapper.readTree(scan.getReportJson());
                for(var record:report.path("records")) {
                    total++;
                    String role=record.path("finding").path("role").asText("unknown");
                    switch (record.path("finding").path("detection_type").asText()) {
                        case "import_lead" -> inventory++;
                        case "linked_operation" -> {
                            if ("configure".equals(record.path("finding").path("operation").asText())) break;
                            linked++;
                            if (!role.isBlank() && !"unknown".equals(role)) answered++;
                            roles.merge(role,1L,Long::sum);
                        }
                        default -> candidates++;
                    }
                    primitives.merge(record.path("finding").path("primitive_name").asText("unknown"),1L,Long::sum);
                    if("linked_operation".equals(record.path("finding").path("detection_type").asText()) && !"configure".equals(record.path("finding").path("operation").asText()) && ("unknown".equals(role) || role.isBlank())) unknown++;
                    String outcome=record.path("plan").path("decision_trace").path("outcome").asText("unknown");
                    if("abstain".equals(outcome)) abstain++;
                    if("recommend".equals(outcome)) recommend++;
                }
            } catch(Exception e) { throw new IllegalStateException("Stored report cannot be read",e); }
        }
        return DashboardStats.builder().totalScans(owned.size()).totalFindings(total)
            .activeScans(owned.stream().filter(s->Set.of("QUEUED","RUNNING").contains(s.getStatus())).count())
            .inventory(inventory).candidates(candidates).linked(linked).answered(answered)
            .unknownRoleCount(unknown).abstentionCount(abstain).recommendationCount(recommend)
            .topPrimitives(series(primitives)).roleDistribution(series(roles)).build();
    }
    private List<Map<String,Object>> series(Map<String,Long> counts) {
        return counts.entrySet().stream().sorted(Map.Entry.<String,Long>comparingByValue().reversed())
            .map(e->Map.<String,Object>of("name",e.getKey(),"count",e.getValue())).toList();
    }
    public List<ScanRecord> getRecentScans(Long owner) {
        return scans.findByUserIdOrderByCreatedAtDesc(owner).stream().limit(10).toList();
    }
}
