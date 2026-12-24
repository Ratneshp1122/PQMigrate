package com.pqmigrate.model;

import jakarta.persistence.*;
import lombok.*;
import java.time.Instant;
import com.fasterxml.jackson.annotation.JsonIgnore;

@Entity
@Table(name = "scan_records")
@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class ScanRecord {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private Long userId;

    private String projectName;

    private String githubUrl;

    private String status; // PENDING, SCANNING, COMPLETE, FAILED

    private String stage;
    private String targetId;
    private String sourceRef;
    @JsonIgnore private String attemptId;
    private int attempts;
    private Instant leaseUntil;
    private int progressFiles;
    private int progressFindings;
    @Column(length = 2000)
    private String failureReason;
    private String reportSha256;
    @Column(columnDefinition="text")
    @JsonIgnore private String provenanceJson;
    @JsonIgnore @Column(columnDefinition="text") private String sarifJson;
    @JsonIgnore @Column(columnDefinition="text") private String cbomJson;
    @Version
    private Long version;

    @Column(columnDefinition="text")
    @JsonIgnore private String reportJson;

    private int filesScanned;

    private int totalFindings;

    private Instant createdAt;
    
    private Instant completedAt;

    @PrePersist
    public void prePersist() {
        this.createdAt = Instant.now();
    }
}
