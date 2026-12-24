package com.pqmigrate.service;

import com.pqmigrate.config.JwtTokenProvider;
import com.pqmigrate.dto.AuthResponse;
import com.pqmigrate.dto.LoginRequest;
import com.pqmigrate.dto.RegisterRequest;
import com.pqmigrate.model.User;
import com.pqmigrate.repository.UserRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.security.authentication.AuthenticationManager;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;

@Service
@RequiredArgsConstructor
public class AuthService {

    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final JwtTokenProvider tokenProvider;
    private final AuthenticationManager authenticationManager;

    public AuthResponse register(RegisterRequest request) {
        if(request.getEmail()==null || request.getEmail().length()>200 || !request.getEmail().matches("[^\\s@]+@[^\\s@]+\\.[^\\s@]+")
            || request.getPassword()==null || request.getPassword().length()<12 || request.getPassword().length()>64)
            throw new org.springframework.web.server.ResponseStatusException(org.springframework.http.HttpStatus.BAD_REQUEST,"Valid email and 12-64 character password required");
        if (userRepository.findByEmail(request.getEmail()).isPresent()) {
            throw new org.springframework.web.server.ResponseStatusException(org.springframework.http.HttpStatus.CONFLICT,"Account already exists");
        }

        User user = User.builder()
                .email(request.getEmail())
                .passwordHash(passwordEncoder.encode(request.getPassword()))
                .role("USER")
                .build();

        userRepository.save(user);

        String token = tokenProvider.generateToken(user.getEmail());
        return new AuthResponse(token);
    }

    public AuthResponse login(LoginRequest request) {
        authenticationManager.authenticate(
                new UsernamePasswordAuthenticationToken(request.getEmail(), request.getPassword())
        );

        String token = tokenProvider.generateToken(request.getEmail());
        return new AuthResponse(token);
    }
}
