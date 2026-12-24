package com.pqmigrate.config;

import com.pqmigrate.repository.ScanRecordRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.amqp.core.*;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.context.annotation.*;
import org.springframework.scheduling.annotation.*;
import org.springframework.data.domain.PageRequest;
import java.time.Instant;
import java.util.UUID;

/** Durable database jobs are authoritative; RabbitMQ carries repeatable wake-up notifications.
 * A crash between DB commit and publication is repaired by the next relay pass.
 * Duplicate notifications cannot acquire an already leased/completed job.
 */
@Configuration @EnableScheduling @RequiredArgsConstructor
@ConditionalOnProperty(name="live.transport",havingValue="rabbit")
public class QueueRelay {
    private final ScanRecordRepository scans;
    private final RabbitTemplate rabbit;
    @Bean Queue scanQueue() { return new Queue("pqmigrate.scans",true); }
    @Scheduled(fixedDelay=10_000)
    public void relay() {
        for(Long id:scans.notificationIds(Instant.now(),PageRequest.of(0,100))) {
            var correlation=new org.springframework.amqp.rabbit.connection.CorrelationData(UUID.randomUUID().toString());
            rabbit.convertAndSend("","pqmigrate.scans",id.toString(),message->{
                message.getMessageProperties().setDeliveryMode(MessageDeliveryMode.PERSISTENT);
                message.getMessageProperties().setExpiration("60000"); return message;
            },correlation);
            try {
                if(!correlation.getFuture().get(5,java.util.concurrent.TimeUnit.SECONDS).isAck()) break;
            } catch(Exception e) { break; } // Unpublished DB jobs remain eligible for another pass.
        }
    }
}

