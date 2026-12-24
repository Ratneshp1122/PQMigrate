package com.pqmigrate.controller;
import org.springframework.http.ProblemDetail;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
@RestControllerAdvice
public class ApiErrorHandler {
    @ExceptionHandler(ResponseStatusException.class)
    public ProblemDetail invalidRequest(ResponseStatusException error) {
        return ProblemDetail.forStatusAndDetail(error.getStatusCode(),error.getReason()==null?"Request could not be completed":error.getReason());
    }
}
