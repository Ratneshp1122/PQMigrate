package com.pqmigrate.controller;
import com.pqmigrate.service.DashboardService;
import com.pqmigrate.repository.UserRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.HttpStatus;
@RestController @RequestMapping("/api/dashboard") @RequiredArgsConstructor
public class DashboardController {
    private final DashboardService dashboard;
    private final UserRepository users;
    private Long owner(Authentication auth) {
        return users.findByEmail(auth.getName()).orElseThrow(()->new ResponseStatusException(HttpStatus.UNAUTHORIZED)).getId();
    }
    @GetMapping("/stats") public Object stats(Authentication auth){ return dashboard.getStats(owner(auth)); }
    @GetMapping("/recent") public Object recent(Authentication auth){ return dashboard.getRecentScans(owner(auth)); }
}
