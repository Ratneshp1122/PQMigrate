package com.pqmigrate.repository;
import com.pqmigrate.model.ScanEvent;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.domain.Pageable;
import java.util.List;
public interface ScanEventRepository extends JpaRepository<ScanEvent,Long> {
    List<ScanEvent> findByScanIdAndIdGreaterThanOrderByIdAsc(Long scanId, Long after, Pageable page);
}
