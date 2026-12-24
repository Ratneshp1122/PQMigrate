package com.pqmigrate.model;

import jakarta.persistence.*;
import lombok.*;
import java.time.Instant;

@Entity @Data @Builder @NoArgsConstructor @AllArgsConstructor
@Table(name="scan_events", indexes=@Index(columnList="scanId,id"))
public class ScanEvent {
    @Id @GeneratedValue(strategy=GenerationType.IDENTITY) private Long id;
    private Long scanId;
    private String stage;
    private int files;
    private int findings;
    private String message;
    private Instant timestamp;
}

