# Spring Boot live dashboard - Monday review runbook

Status: local and container review flows implemented and runtime-verified. Recommended dashboard: http://127.0.0.1:5174 (React/Nginx, Spring API, PostgreSQL, RabbitMQ and Python worker). The fallback development profile uses port 5173 and persistent H2.

## What runs

- Recommended container dashboard at http://127.0.0.1:5174; fallback React development server at port 5173.
- Java 21 / Spring Boot API: prepared container mapping at port 18080; fallback development API at port 8080.
- Independent Python worker using the existing scanners, resolver, planner and exporters.
- Persistent H2 database in the local profile. The previous scaffold database is preserved.
- Complete container stack in deployment/compose.yaml: frontend/Nginx, Spring API, PostgreSQL, RabbitMQ and independent Python worker. Its end-to-end Paramiko scan and exports were verified. This is a local review deployment, not a production-readiness certification.

New analysis accepts public HTTPS repository URLs from GitHub, GitLab and Bitbucket, or GitHub owner/repository shorthand, with an optional branch or tag. The worker shallow-clones the repository and records its exact commit before static analysis. Private repositories, authentication and other Git hosts are not supported. The alternative Prepared snapshots tab retains operator-approved snapshots from deployment/targets.json. Paramiko and PyJWT are real staged development sources, not held-out evaluation repositories. Fixtures are labelled developer-authored.

Semantic analysis is bounded to supported Python and Go operations. Other retained language files are recorded as out of scope; an unsupported-only repository produces explicit analysis errors rather than a clean-security assertion. Acquisition is bounded to 120 seconds and 250 MB; the analysis snapshot has further file/size limits. Target code is never installed or executed.

## Recommended: start the prepared microservices demonstration

Docker Desktop must be running. This workstation has generated, ignored credentials in runtime/compose-review.env. From the project root:

```powershell
docker compose -p pqmigrate-review --env-file runtime/compose-review.env -f deployment/compose.yaml up -d
```

Open http://127.0.0.1:5174. The public introduction opens first; choose Open workspace for the authenticated analysis overview. The prepared review configuration exposes the API at loopback port 18080. Login accounts are separate from the H2 fallback. You can create a local account through the login page; the verification account credentials are stored only in runtime/review-account-e34cb848.json.

To reproduce through the complete frontend proxy:

```powershell
.\.venv-live\Scripts\python.exe scripts/verify_live_dashboard.py --api http://127.0.0.1:5174
```

To stop the container stack while preserving data:

```powershell
docker compose -p pqmigrate-review --env-file runtime/compose-review.env -f deployment/compose.yaml stop
```

## Optional fallback: start on this Windows workstation

From the project directory:

```powershell
cd 'D:\workspace\pqmigrate-push-stage'
# First installation, or after dependency changes:
pwsh -NoProfile -File .\scripts\start_live_dashboard.ps1 -Mode Setup
# Start API, worker and frontend in the background:
pwsh -NoProfile -File .\scripts\start_live_dashboard.ps1
```

Java 21, Maven, Node/npm and Python 3.12+ must be installed. The script can locate the Java 21 and Python 3.12 installations on this workstation. Existing built dependencies are already present here. Setup uses the normal Maven cache; this session's build used the workspace cache under ../tmp/m2-live.

Open http://127.0.0.1:5173. Use **Create a local review account**, choose a valid email-shaped identifier and a password of 12-64 characters, then sign in. No public email is sent. There is no preconfigured administrator account.

The launcher generates local JWT and worker secrets in runtime/live-secrets.json, which is Git-ignored. Do not publish runtime/ or use these local credentials in a public deployment.

To stop only the service trees recorded by this launcher:

```powershell
pwsh -NoProfile -File .\scripts\stop_live_dashboard.ps1
```

Stop the services before rebuilding the JAR on Windows: a running JVM locks its JAR.

## Live demonstration

### Scan a public repository

1. Open the dashboard, choose Open workspace, and sign in or create a local account.
2. Choose **New analysis**, then **Repository URL**.
3. Paste `https://github.com/golang-jwt/jwt` (or another supported public repository).
4. Optionally specify a branch or tag; otherwise the default branch is used.
5. Click **Queue analysis** and watch acquisition and analysis events.
6. Inspect findings, evidence, unresolved roles and analysis notes. Expand source identity to see the repository URL and exact commit.
7. Download JSON, SARIF or CBOM. A lack of findings does not establish that the repository is secure.

Reproduce the remote path through the actual frontend proxy:

```powershell
.\.venv-live\Scripts\python.exe scripts/verify_live_dashboard.py --api http://127.0.0.1:5174 --repository golang-jwt/jwt
```

After changing application code, rebuild and recreate services:

```powershell
docker compose -p pqmigrate-review --env-file runtime/compose-review.env -f deployment/compose.yaml up -d --build
```

### Scan a prepared snapshot

1. Open **New analysis**.
2. Choose **Prepared snapshots**, then **Paramiko source snapshot**.
3. Click **Queue analysis**. The API responds with 202 and a scan ID.
4. Observe worker stages and actual file/finding counters. Percentages are deliberately omitted because work per file varies.
5. At completion, filter for `ed25519key.py`.
6. Inspect the verification operation at line 211. Show the source excerpt and SHA-256, inferred role, evidence classification, rule, decision trace and migration blockers.
7. Inspect an unknown role or abstaining record. Explain the evidence that is missing.
8. Expand **Source identity and reproducibility**. A content manifest identifies the exact acquired source. The analyzer hash and dirty-worktree flag prevent a Git HEAD from being presented as a clean release assertion.
9. Download JSON, SARIF and CBOM. These exports derive from the same accepted analysis result.
10. Run **Review fixtures** to demonstrate parser failures as COMPLETE_WITH_ERRORS. Failure and absence of findings never mean secure.

All recommendations remain advisory. The old placeholder patch-success endpoints now reject patch/rollback requests with HTTP 409.

## Reproduce the integration check

Start the stack first:

```powershell
.\.venv-live\Scripts\python.exe scripts/verify_live_dashboard.py
.\.venv-live\Scripts\python.exe scripts/verify_live_dashboard.py --target pyjwt
.\.venv-live\Scripts\python.exe scripts/verify_live_dashboard.py --target review-fixtures
```

This creates a dedicated local test account, queues a real scan, captures its SSE stream, verifies the canonical result and downloads all three export formats. Credentials remain in the ignored runtime/review-account.json file and are not printed by the verifier. Logs, artifacts and verification summaries are under runtime/.

On environments with restricted loopback access, run this command in the same normal user environment as the services.

## Tests

```powershell
$env:PYTHONUTF8='1'
.\.venv-live\Scripts\python.exe -m pytest -q -p no:cacheprovider --basetemp=runtime/pytest-check
cd backend
mvn test
cd ../frontend
npm run build
```

Backend integration cases cover durable claims, duplicate completion, stale attempts, expired leases, cancellation, invalid reports, parser-error status, cross-user access, worker authentication, SSE replay and browser-origin restrictions. Worker tests exercise source hashing, acquisition limits, actual findings, source excerpts, parser errors and exports.

A successful build or replay establishes an engineering behaviour. It does not establish independently labelled detection accuracy, migration-advice correctness, security certification or production capacity.

## Architecture and durability

```mermaid
flowchart LR
  UI[React dashboard] --> API[Spring API / orchestration]
  API --> DB[(Persistent jobs, events, findings and reports)]
  DB --> Relay[Optional Rabbit notification relay]
  Relay --> Rabbit[RabbitMQ]
  Rabbit --> Worker[Independent Python worker]
  Worker -->|Authenticated claim / heartbeat / result| API
  Worker --> Engine[Existing analysis engine]
  Engine --> Artifacts[(Snapshot, reports and manifest)]
  API -->|Persisted SSE progress| UI
```

Job and event timestamps use UTC instants and serialize with an explicit Z suffix; the browser displays local time. The Nginx proxy resolves API service DNS dynamically and disables buffering for SSE.

The local worker polls the durable database job queue through the internal API. In RabbitMQ mode, the relay repeatedly publishes eligible job IDs with publisher confirms and a message expiry. The database remains authoritative: a committed job cannot disappear because a notification was lost. Notifications may be duplicated; claim ownership and idempotent completion prevent duplicate accepted findings. This is not an exactly-once claim, nor a transactional-outbox implementation.

- Claim: pessimistic database lock, unique attempt ID, 90-second lease.
- Heartbeat: renew lease while the worker is alive.
- Recovery: an expired lease can be reclaimed; at most three claimed attempts.
- Deterministic analysis failures: terminal FAILED, with retained diagnostics.
- Stale worker: cannot publish over a successor or cancelled scan.
- Completion: findings, report and terminal event persist in one transaction.
- Events: persisted IDs support browser reconnect/replay; polling remains available.
- Snapshot: bounded copy, no symlink following, no target imports/builds, 10,000 copied files / 100 MB / 2 MB per retained file; 300-second child-analysis deadline.

The worker adds bounded source_evidence excerpts to dashboard records. Export schemas omit these excerpts through the existing exporters. This is a presentation extension, not a new inference result.

## Container profile

Provide deployment/.env locally with strong independent values for JWT_SECRET, WORKER_TOKEN, DATABASE_PASSWORD, RABBIT_PASSWORD and absolute STUDY_SCOPES_DIR. Use an alphanumeric Rabbit password, or URL-encode credentials in AMQP_URL. Do not commit the file.

```powershell
docker compose --env-file deployment/.env -f deployment/compose.yaml config --quiet
docker compose --env-file deployment/.env -f deployment/compose.yaml up --build -d
# Frontend is included in Compose at http://127.0.0.1:5174.
```

Do not run the local API and container API on port 8080 simultaneously. Database and artifact volumes are persistent. Source scopes are mounted read-only. Worker containers have CPU/memory limits. Internal worker endpoints use an independent shared secret; external user APIs use JWT and ownership checks.

## Known boundaries before an external deployment

- Both local and PostgreSQL/RabbitMQ flows were runtime-verified, including live events and three export formats. Load, HA, disaster recovery and production hardening remain separate validation tasks.
- Single-node H2 is a review profile, not an HA deployment.
- Container configuration is not evidence of load-tested scalability or availability.
- Database schema creation currently uses Hibernate update; managed, reviewed migrations and upgrade tests remain required for production.
- No public hosting, arbitrary remote acquisition, SSO, organization roles, managed secret store, distributed tracing, retention automation or malware-grade sandbox claim.
- The API currently returns full findings for a scan. Pagination, query indexing and SSE admission limits are needed before large multi-tenant workloads.
- Go parser-failure accounting is not yet as complete as the worker's explicit Python syntax-failure accounting.
- No trained ML model or general automated PQC transformation is introduced by this dashboard.
- Full source snapshots and excerpts may be sensitive. Keep the demonstration local and authorize access and retention before using private repositories.

## Monday talking points

"The interface is a control plane around our existing analysis engine. Each displayed decision is linked to source evidence and versioned rules. Unknowns and blockers are first-class results. We demonstrate a live asynchronous scan and reproducible outputs; broader accuracy and production deployment require their own evaluation."


