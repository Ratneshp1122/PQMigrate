# PQMigrate | D71–D100 engineering roadmap

**Corrected 24 December 2026.** D70s is the last completed checkpoint. The original D numbers below represent deliverables, some spanning multiple days. No ML training or release milestone is marked complete here.

## Remaining engineering work

| Milestones | Purpose | Original estimate |
|---|---|---|
| D71–D80 | Machine learning, blinded labels and evaluation | 5–8 weeks |
| D81–D90 | Controlled migration and validation | 5–8 weeks |
| D91–D100 | Production engineering and release review | 4–6 weeks |

The remaining estimate is **14–22 weeks** of sequential engineering, subject to independent review, data access and provider availability. The 21–32 weeks in the historical extract includes D51–D70. At D70s the original cohort stands at 314/623, below the original D70 target of 374/623. D80's 437/623 target requires 123 additional supported answers. Keep ML suggestions separate from source-supported counts.

## How the industry work fits

The [Cloudflare, BitGo and BNB Chain prototype](INDUSTRY-PROTOTYPE-P01-P30.md) has separate P numbers. Its dates are optional demonstration targets, not estimates for the full engineering plan. When capacity conflicts, protect D71–D72 and reduce the demonstration scope. Do not add prototype estimates to the engineering schedule as if work were independent.

| Prototype | Engineering milestones | Integration |
|---|---|---|
| P01–P08 | D71–D74, D76 | Capture provider, cross-package provenance and redacted JWT metadata as distinct evidence sources. Mask predictions from annotators and isolate repositories before fitting models. |
| P09–P14 | D75–D78, D81 | Use dependency and owner evidence as graph features and policy inputs. Calibrate scores and route uncertainty to reviewers. |
| P15–P20 | D81–D83, D89, D97 | Order migration prerequisites, identify blockers and show the least-ready component. |
| P21–P22 | D79–D80 | Compare the prototype with static-only runs. A demonstration cannot satisfy the independent benchmark gate. |
| P23–P26 | D84–D90 | Treat compatibility and rollback rehearsals as inputs to the bounded signature and key-establishment work. |
| P27–P30 | D91–D100 | Feed monitoring and repeatability results into production engineering. Retain scaling, security, recovery and release checks. |

**First action at D71.** Freeze source manifests, labels, provenance and repository splits. Keep the 102 prior evidence checks out of independent gold data. Mark the two metadata cases for adjudication. Preserve an untouched evaluation set before any active learning.

## Recovered planning record

The following is the original D71–D100 plan and its testing protocol from the earlier project conversation. Targets remain prospective.

# PHASE 3 — Machine learning and cryptographic intelligence

## D71–D80

**Objective:** Improve difficult classifications and analyst productivity while maintaining explainability.

We should introduce ML only after our deterministic foundation and evaluation methodology are sufficiently mature.

### D71 — Dataset engineering

Create a versioned dataset containing:

- Cryptographic operation.
- Source language.
- Algorithm.
- Role.
- Provider.
- Context.
- Key provenance.
- Evidence.
- Human label.
- Ambiguity status.
- Repository and commit.
- Licensing information.

Maintain separate partitions for synthetic fixtures, real-code developer labels and independent human annotations.

### D72 — Annotation and adjudication platform

Develop an internal dashboard for reviewers.

- Blind annotation.
- Randomised case distribution.
- Independent reviewer accounts.
- Disagreement records.
- Adjudication.
- Raw agreement.
- Cohen's κ.
- Annotation history.
- Dataset freezing.

The review interface must hide PQMigrate predictions.

### D73 — Classical ML baseline

Train and evaluate:

- Logistic regression.
- Random forest.
- Gradient boosting.
- Support vector machines.

Use features such as:

- Imported libraries.
- API names.
- Argument types.
- Call relationships.
- Key origins.
- Surrounding operations.

Measure whether ML adds value beyond deterministic rules.

### D74 — Code representation models

Evaluate pretrained code representations.

- CodeBERT.
- GraphCodeBERT.
- UniXcoder.
- Suitable locally deployable code embedding models.

Potential applications:

- Semantic similarity.
- Wrapper classification.
- Operation clustering.
- Analyst search.
- Candidate prioritisation.

### D75 — Graph-based learning

Investigate whether graph models improve role inference.

```text
Key Generation
      │
      ▼
Private Key
      │
      ▼
Wrapper Function
      │
      ▼
Payment Service
      │
      ▼
Signature Operation
```

Evaluate graph features and graph neural networks only if the labelled dataset supports meaningful experimentation.

### D76 — Hybrid inference engine

Combine independent evidence sources.

```text
          Static Analysis
                │
          Type Resolution
                │
           Data Flow
                │
          ML Prediction
                │
          Policy Rules
                ▼
       Evidence Aggregation
                │
        ┌───────┴───────┐
        ▼               ▼
    Supported        Abstain
    Conclusion
```

ML predictions must remain distinguishable from directly proven operations.

### D77 — Confidence calibration

- Reliability diagrams.
- Calibration curves.
- Expected calibration error.
- Selective prediction.
- Risk-coverage curves.
- Threshold selection.
- Out-of-distribution detection.

The system should communicate when its inference is unreliable.

### D78 — Active learning

Prioritise human review for:

- Conflicting predictions.
- Unfamiliar libraries.
- New API patterns.
- High-impact unresolved findings.
- Low-confidence classifications.

Human-reviewed results enter subsequent versioned datasets.

### D79 — External tool comparison

Compare against reproducible configurations of:

- Semgrep.
- CodeQL.
- CryptoScan.
- Sonar Cryptography.
- Appropriate CBOM generation tools.

Use the same repositories, source revisions, operation definitions and failure accounting.

A tool that only provides inventory should be evaluated on inventory capabilities separately from role resolution.

### D80 — Research evaluation gate

| Metric | Target |
|---|---:|
| Independently reviewed real-code cases | 300+ |
| Real repositories | 75+ |
| Original role coverage | ≥70% |
| Role precision | ≥95% |
| Operation recall | ≥85% |
| False-recommendation rate | <2% |
| Independent annotators | At least 2 |

Report confidence intervals, category-level results and repository-separated evaluation.

**External dependency:** Genuine human annotation cannot be replaced by AI-generated labels.

---

# PHASE 4 — Migration and controlled automation

## D81–D90

**Objective:** Progress from identifying cryptographic dependencies to safely assisting their migration.

### D81 — Standards-aware migration knowledge base

Maintain versioned records covering:

- ML-KEM.
- ML-DSA.
- SLH-DSA.
- Applicable protocol and provider specifications.
- Hybrid migration pathways.
- Deprecation information.
- Compatibility prerequisites.
- Supported implementations.

Every recommendation should identify the applicable specification and rule version.

### D82 — Migration playbook engine

Introduce structured playbooks.

```yaml
source:
  primitive: RSA
  role: signature

target:
  family: post_quantum_signature
  candidate: ML-DSA

requirements:
  - supported_provider
  - compatible_message_format
  - compatible_public_key_distribution
  - interoperability_tests
  - human_approval
```

The mapper should reject unsupported substitutions.

### D83 — Migration compatibility engine

Evaluate:

- Provider availability.
- Language support.
- Runtime versions.
- Protocol constraints.
- Certificate compatibility.
- Message-size limitations.
- Storage requirements.
- External consumers.
- Hardware support.

### D84 — ML-DSA bounded transformation

Create a controlled test application with a standard signing interface.

Implement a supported ML-DSA provider using established libraries.

Verify:

- Key generation.
- Signing.
- Verification.
- Modified-message rejection.
- Incorrect-key rejection.
- Serialization.
- Interoperability.

### D85 — ML-KEM bounded integration

Create a controlled key-establishment test application.

Use established standard implementations for:

- Key generation.
- Encapsulation.
- Decapsulation.
- Shared-secret agreement.
- Failure handling.
- Interoperability.

Keep key establishment distinct from application data encryption.

### D86 — Migration performance laboratory

Measure:

| Measurement | Purpose |
|---|---|
| Key generation time | Provisioning impact |
| Signing time | Application latency |
| Verification time | Validation throughput |
| Encapsulation time | Session establishment |
| Memory consumption | Deployment feasibility |
| Public key size | Storage and transport |
| Signature size | Message overhead |
| CPU utilisation | Infrastructure planning |

Publish measured results with hardware and software versions.

### D87 — Controlled patch generation

- AST-aware transformations.
- Dependency updates.
- Patch previews.
- Unified diffs.
- Change explanations.
- Explicit scope restrictions.
- Rollback instructions.

Patches should initially be generated only inside isolated workspaces.

### D88 — Automated validation pipeline

Every proposed patch passes through:

```text
Original Application Tests
            ↓
    Isolated Transformation
            ↓
      Compilation Checks
            ↓
        Unit Tests
            ↓
    Integration Tests
            ↓
   Interoperability Tests
            ↓
      Performance Checks
            ↓
       Human Review
```

### D89 — PatchGate 2.0

A transformation requires:

- Confirmed role evidence.
- A supported migration playbook.
- Compatible provider.
- No unresolved critical prerequisites.
- Passing original application tests.
- Passing transformed application tests.
- Successful interoperability validation.
- Available rollback.
- Explicit human approval.

Failure of any mandatory condition blocks automatic application.

### D90 — End-to-end migration demonstration

Demonstrate the complete workflow.

```text
Import Repository
       ↓
Discover Cryptography
       ↓
Resolve Semantic Role
       ↓
Generate CBOM
       ↓
Evaluate Migration Risk
       ↓
Select Migration Playbook
       ↓
Generate Proposed Patch
       ↓
Validate Transformation
       ↓
Human Approval
       ↓
Generate Final Evidence Report
```

This is the milestone where we should be able to demonstrate verified migration on supported fixtures.

---

# PHASE 5 — Scalability, reliability and production engineering

## D91–D100

**Objective:** Build an independently reproducible, secure and scalable application platform.

### D91 — Microservices architecture refinement

Evolve the existing Spring Boot architecture.

```text
                  API Gateway
                       │
      ┌────────────────┼────────────────┐
      ▼                ▼                ▼
 Authentication    Repository       Dashboard
    Service          Service          Service
                       │
                   RabbitMQ
                       │
      ┌────────────────┼────────────────┐
      ▼                ▼                ▼
 Scanner Workers   Graph Engine    Report Engine
      │                │                │
      └────────────────┼────────────────┘
                       ▼
                  PostgreSQL
                       │
                Artifact Storage
```

Split services only where independent scaling, isolation or deployment justifies the additional complexity.

### D92 — Distributed scanning

- Parallel repository analysis.
- Worker pools.
- Job partitioning.
- Queue management.
- Backpressure.
- Retry policies.
- Dead-letter queues.
- Idempotent execution.
- Worker resource limits.

### D93 — Incremental scanning 2.0

When one file changes, recompute affected relationships.

```text
Changed File
     ↓
Changed Symbols
     ↓
Affected Dependencies
     ↓
Affected Operations
     ↓
Updated Findings
```

Verify incremental results against complete rescans.

### D94 — Database and graph optimisation

- PostgreSQL indexing.
- Query optimisation.
- Graph traversal benchmarks.
- Artifact deduplication.
- Historical snapshots.
- Data retention policies.
- Cache invalidation.
- Large-result pagination.

Evaluate whether a dedicated graph database is justified by measured workloads.

### D95 — Application security hardening

- OIDC and SSO.
- MFA integration.
- Role-based access control.
- Tenant isolation.
- Least-privilege workers.
- Secret management.
- Secure repository acquisition.
- Source-code retention controls.
- Immutable audit records.
- Dependency integrity checks.

### D96 — Observability and reliability

Integrate:

- OpenTelemetry.
- Prometheus.
- Grafana.
- Structured logging.
- Distributed tracing.
- Health checks.
- Resource consumption tracking.
- Failure alerts.

Track scanner-specific metrics alongside application metrics.

### D97 — Dashboard 2.0

The dashboard should have dedicated views for:

1. Overview.
2. Repositories.
3. Cryptographic inventory.
4. Semantic role coverage.
5. Dependency explorer.
6. Certificate inventory.
7. Migration readiness.
8. Risk prioritisation.
9. Unresolved evidence.
10. Migration simulations.
11. Patch approvals.
12. Benchmark results.
13. Reports.
14. Audit logs.
15. System health.

Preserve the existing minimal beige, retro-inspired visual identity.

### D98 — Deployment and disaster recovery

- Docker Compose.
- Kubernetes deployment manifests.
- Offline installation.
- Database backup.
- Restore verification.
- Versioned configuration.
- Upgrade testing.
- Rollback testing.
- Worker interruption recovery.

### D99 — Complete independent benchmark

Run a frozen evaluation over a broader repository corpus.

| Test dimension | Target |
|---|---:|
| Repositories | 100+ |
| Language ecosystems | 12+ |
| Regression fixtures | 1,000+ |
| Independently reviewed real cases | 500+ |
| Automated tests | 1,000+ |
| External comparison tools | 3–5 |
| Validated migration families | 2+ |

Measure accuracy, coverage, throughput, resource consumption, failure rates and reproducibility.

### D100 — Release candidate

Prepare:

- Versioned source code.
- Reproducible build.
- Installation documentation.
- API documentation.
- Architecture documentation.
- Supported-language matrix.
- Supported-operation matrix.
- Limitations register.
- Security review.
- Benchmark dataset documentation.
- Evaluation results.
- Migration validation evidence.
- Deployment package.
- Release notes.

**Proposed release identifier:** `v1.0.0-rc.1`

Release requires completing the applicable quality gates.

---

# 3. Timeline

The D-numbers represent engineering milestones. Some will require multiple working days.

| Phase | Milestones | Estimated duration |
|---|---|---:|
| Semantic resolution | D51–D60 | 3–4 weeks |
| Enterprise discovery | D61–D70 | 4–6 weeks |
| Machine learning | D71–D80 | 5–8 weeks |
| Controlled migration | D81–D90 | 5–8 weeks |
| Production engineering | D91–D100 | 4–6 weeks |
| **Total** | **50 milestones** | **21–32 weeks** |

Approximately five to eight months of concentrated engineering, with additional time possible for independent evaluation and external review.

---

# 4. Testing protocol after every DXX

From D51 onwards, I propose the following mandatory workflow.

```text
1. Record the existing limitation
2. Preserve a failing example
3. Implement the improvement
4. Run targeted unit tests
5. Run negative controls
6. Run regression tests
7. Verify previous high-confidence answers
8. Rerun affected repository scans
9. Compare before and after
10. Update the logbook
11. Record unresolved limitations
12. Commit the verified milestone
```

After every five milestones, perform a complete repository replay.

## Metrics recorded after each milestone

| Metric | Requirement |
|---|---|
| Previous known answers | Preserve or explicitly adjudicate |
| Newly resolved operations | Record evidence |
| Newly discovered operations | Report separately |
| Precision | Measure on labelled cases |
| Recall | Measure on labelled cases |
| Abstention rate | Record |
| Role coverage | Original and expanded cohorts |
| Parser failure rate | Record all failures |
| Scan duration | Measure |
| Peak memory | Measure |
| Unsupported cases | Document |
| Regression failures | Resolve before advancement |

---

