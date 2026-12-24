package com.pqmigrate.dto;

import lombok.Data;

@Data
public class ScanRequest {
    private String targetId;
    private String githubUrl;
    private String ref;
}
