package com.pqmigrate;

import com.pqmigrate.model.User;
import com.pqmigrate.repository.UserRepository;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.security.test.context.support.WithMockUser;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest(properties={"spring.datasource.url=jdbc:h2:mem:privatepilot;DB_CLOSE_DELAY=-1",
    "spring.jpa.hibernate.ddl-auto=create-drop","jwt.secret=integration-test-secret-at-least-32-characters",
    "live.worker-token=integration-worker-token-at-least-32-characters",
    "live.private-only=true","live.registration-enabled=false"})
@ActiveProfiles("dev") @AutoConfigureMockMvc
class PrivatePilotTest {
    @Autowired MockMvc mvc;
    @Autowired UserRepository users;

    @Test void registrationIsClosed() throws Exception {
        mvc.perform(post("/api/auth/register").contentType("application/json")
            .content("{}")).andExpect(status().isForbidden());
    }

    @Test @WithMockUser(username="owner@example.test")
    void noRemoteOrOwnerlessTargets() throws Exception {
        users.save(User.builder().email("owner@example.test").passwordHash("unused").role("USER").build());
        mvc.perform(post("/api/scans").contentType("application/json")
            .content("{\"githubUrl\":\"golang-jwt/jwt\"}")).andExpect(status().isForbidden());
        mvc.perform(get("/api/scans/targets")).andExpect(status().isOk()).andExpect(content().json("[]"));
    }
}
