package com.pqmigrate.dto;
import lombok.*;
import java.util.*;
@Data @Builder @NoArgsConstructor @AllArgsConstructor
public class DashboardStats {
    private long totalScans;
    private long activeScans;
    private long totalFindings;
    private long inventory;
    private long candidates;
    private long linked;
    private long answered;
    private long unknownRoleCount;
    private long abstentionCount;
    private long recommendationCount;
    private List<Map<String,Object>> topPrimitives;
    private List<Map<String,Object>> roleDistribution;
}
