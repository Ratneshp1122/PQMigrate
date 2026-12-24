package com.pqmigrate.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.JsonNode;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;
import java.nio.file.*;
import java.util.*;

/** Operator-curated local snapshots only. Never accepts a filesystem path or clone URL from a user. */
@Component
public class TargetCatalog {
    @Value("${live.targets-file:../deployment/targets.json}") private String file;
    @Value("${live.private-only:false}") private boolean privateOnly;

    public boolean allowsRemote() { return !privateOnly; }

    public List<Map<String,String>> list(Long owner) {
        try {
            JsonNode root=new ObjectMapper().readTree(Files.readString(Path.of(file)));
            List<Map<String,String>> targets=new ArrayList<>();
            Set<String> ids = new HashSet<>();
            for(JsonNode t:root.path("targets")) {
                if (!ids.add(t.path("id").asText())) throw new IllegalArgumentException("Duplicate target");
                if ((privateOnly || t.path("path").asText().startsWith("/sources/private"))
                        && (!t.has("ownerId") || t.path("ownerId").asLong() <= 0)) continue;
                if (t.has("ownerId") && (!t.path("ownerId").isIntegralNumber()
                    || !t.path("ownerId").canConvertToLong() || t.path("ownerId").longValue()!=owner)) continue;
                targets.add(Map.of(
                "id",t.path("id").asText(),"name",t.path("name").asText(),
                "description",t.path("description").asText()));
            }
            return targets;
        } catch(Exception e) { throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,"Target catalog unavailable"); }
    }
    public Map<String,String> require(String id, Long owner) {
        return list(owner).stream().filter(t->t.get("id").equals(id)).findFirst()
            .orElseThrow(()->new ResponseStatusException(HttpStatus.BAD_REQUEST,"Select an approved source snapshot"));
    }
}
