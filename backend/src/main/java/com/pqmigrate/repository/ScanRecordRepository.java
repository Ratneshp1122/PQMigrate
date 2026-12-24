package com.pqmigrate.repository;

import com.pqmigrate.model.ScanRecord;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.domain.Pageable;
import jakarta.persistence.LockModeType;
import java.time.Instant;

public interface ScanRecordRepository extends JpaRepository<ScanRecord, Long> {
    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select s from ScanRecord s where s.status='QUEUED' or (s.status='RUNNING' and s.leaseUntil < :now) order by s.id")
    List<ScanRecord> claimable(Instant now, Pageable page);
    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select s from ScanRecord s where s.id=:id")
    Optional<ScanRecord> locked(Long id);
    @Query("select s.id from ScanRecord s where s.status='QUEUED' or (s.status='RUNNING' and s.leaseUntil < :now) order by s.id")
    List<Long> notificationIds(Instant now, Pageable page);
    List<ScanRecord> findTop10ByOrderByCreatedAtDesc();
    List<ScanRecord> findByUserIdOrderByCreatedAtDesc(Long userId);
    Optional<ScanRecord> findByIdAndUserId(Long id, Long userId);
}
