package com.pqmigrate.service;

import java.nio.file.Files;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.springframework.test.util.ReflectionTestUtils;
import org.springframework.web.server.ResponseStatusException;
import static org.junit.jupiter.api.Assertions.*;

class TargetCatalogTest {
    @Test void privateModeRequiresOwner(@TempDir Path dir) throws Exception {
        var file = dir.resolve("targets.json");
        Files.writeString(file, """
            {"targets":[{"id":"public","path":"/sources/private"}]}
            """);
        var catalog = new TargetCatalog();
        ReflectionTestUtils.setField(catalog, "file", file.toString());
        ReflectionTestUtils.setField(catalog, "privateOnly", true);
        assertFalse(catalog.allowsRemote());
        assertTrue(catalog.list(1L).isEmpty());
    }

    @Test void restrictsPrivateCheckoutToItsOwner(@TempDir Path dir) throws Exception {
        var file = dir.resolve("catalog.json");
        Files.writeString(file, """
            {"targets":[{"id":"internal","name":"Private","ownerId":4,"path":"/source"}]}
            """);
        var catalog = new TargetCatalog();
        ReflectionTestUtils.setField(catalog, "file", file.toString());
        assertTrue(catalog.list(3L).isEmpty());
        assertThrows(ResponseStatusException.class, () -> catalog.require("internal",3L));
        assertFalse(catalog.require("internal",4L).containsKey("path"));
    }
}
