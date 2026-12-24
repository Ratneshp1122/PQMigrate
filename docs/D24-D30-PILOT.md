# PQMigrate D24–D30 operator guide

The local worker produces advisory evidence. Use a disposable test environment for the first pilot. There is no production approval or independent accuracy result in this release.

## Reproduce from the project root

Use Python 3.12 with the root requirements installed. The PowerShell examples assume the existing development environment. Pick new output directories on subsequent runs.

```powershell
$env:PYTHONUTF8='1'
$python = '.\.venv-live\Scripts\python.exe'
& $python -m pytest -q -p no:cacheprovider
& $python worker/scan_runner.py ../study44-workspace/repos/auth0__node-jsonwebtoken runtime/example/auth0
& $python worker/scan_runner.py ../study44-workspace/repos/auth0__node-jsonwebtoken runtime/example/auth0-repeat
Get-Content runtime/example/auth0-repeat/provenance.json -Tail 12
```

Keep the output directory outside the source. Compare graph edges, operations and role counts. Report timestamps, identifiers and file paths can differ across attempts. A cache hit means the worker reused file-local observations. Snapshot hashing, Python syntax checks, Go package and recipient resolution, the planner, dependency graph, risk assessment and exports still run. Do not share the cache directory across customers.

### D24 and D27 · Dependency evidence

- Review direct npm declarations, npm lockfile v2/v3 installation paths, Python requirements, PEP 621 dependencies, Pipfile.lock, direct Maven dependencies, Go module requirements and checksums.
- npm dependency edges follow the closest installed version, including nested copies. A missing child stays unresolved. No package manager is invoked. The worker cannot reconstruct an entire Maven build, Go module graph, dynamic imports, workspace links or Python environment from partial manifests.
- A file's nearest supported manifest provides scope. A recognized package name is a lead. A declared JWS provider link requires both a recognized call and a matching nearest manifest. The graph does not prove runtime loading.
- The live worker writes the edge list in report.json under evidence_graph. The dashboard previews 200 edges. Check the complete JSON for larger graphs. The graph is a report extension and is separate from the standardized CBOM export.

### D25 and D26 · Platform interpretation

Java recognition covers selected imported or fully qualified JCA/JCE getInstance calls. Configuration is counted as a linked API observation. A runtime algorithm selector stays context-dependent. Do not interpret the two sides of a ternary as two executed operations. Java wildcard imports, application-specific providers and arbitrary data flow remain outside this pass.

JavaScript recognition covers selected Node namespace, CommonJS and named imports, JWS calls, key loading/generation and Web Crypto literal or simple object arguments. A JWS call can use a MAC. Its asymmetric role remains unknown. TypeScript and Rust require separate support. Unsupported files and parse failures stay in the report. Empty findings never certify absence of cryptography.

### D28 · Operator policy

Set businessContext on an approved catalog target. For direct worker replay pass the same object as JSON in PQMIGRATE_BUSINESS_CONTEXT.

```json
{"criticality":"high","confidentiality_years":8,"migration_years":2,"planning_horizon_years":10}
```

The triage-v1 score is a review aid from 0 to 7. Criticality contributes 0 for unknown or 1/2/3 for low/medium/high. One or more relevant linked operations contributes 1. A planning-window review contributes 3. High criticality or a planning-window review sets high review priority. Unknown inputs still need manual review.

For a quantum-vulnerable linked confidentiality operation, compare confidentiality lifetime plus migration time against the operator's planning horizon. Equality triggers review. Missing migration duration defaults to zero. Missing lifetime, horizon or relevant operations leaves HNDL unknown. Configuration, certificate parsing and signature operations alone cannot establish exposure. These inputs are planning assumptions. The tool does not observe production traffic.

### D29 · Owner-restricted checkout

1. Provision the approved user in an isolated pilot database before closing registration. Verify the actual numeric account ID. Do not assume it is 1. Keep the database and catalog paired.
2. Mount a clean checkout supplied by an authorized operator. A separate trusted CI step manages checkout and revision pinning. Do not put Git tokens in the catalog or URL. Keep only approved repositories under the private mount.
3. Create a catalog outside version control. Replace 42 with the verified account ID. Point the mount at a parent directory containing the billing checkout.

```json
{"targets":[{"id":"billing","name":"Billing staging","description":"Approved source snapshot","ownerId":42,"path":"/sources/private/billing","businessContext":{"criticality":"high","confidentiality_years":8,"migration_years":2,"planning_horizon_years":10}}]}
```

4. Provide the existing Compose settings, PRIVATE_CATALOG_FILE and PRIVATE_CHECKOUT_DIR as absolute host paths. Use the private overlay on both API and worker. Validate before starting.

```powershell
docker compose --env-file runtime/compose-review.env -f deployment/compose.yaml -f deployment/compose.private.yaml config --quiet
```

5. In a dedicated project, use the same options with up -d --build after checking the mounts. Verify that registration and public URL submission return 403, a second user cannot list or run the target and only the expected owner receives the report. Do not reuse a production database to test this.
6. Private worker copies use a temporary directory. Stored excerpts are withheld. Paths, hashes, identifiers, inferred evidence, caches, database records and failure logs can still contain sensitive metadata. Use restricted storage and access controls. Agree on retention, encryption, backup recovery and disposal before using customer material. The overlay does not implement SSO, a credential broker or a retention service.

The queue worker defaults to 300 seconds for analysis, including local snapshot and export. If a measured private pilot requires more time, set ANALYSIS_TIMEOUT_SECONDS in the Compose environment. Valid limits are 30 to 1800 seconds. The Windows Bouncy Castle replay exceeded 300 seconds. Start with 900 seconds for that lab case, measure on the actual deployment and keep recording timeouts. Standalone scan_runner.py replays bypass the parent timeout.

### D30 · Development replay and independent review

Run the worker on each of the eleven staged Batch 1 directories with the same directory name under a fresh result root. Then run:

```powershell
& $python scripts/review_batch.py runtime/d30-final
```

Check the ledger_check and status columns. A ledger compares retained path and content hashes against the original scope, not the current upstream branch. The summary rejects missing reports or inconsistent engine hashes. Inspect partial results independently. The 11 repositories remain development data.

For a new study follow [the frozen protocol](research/study44/HELD_OUT_EVALUATION.md). Include prior development and annotation families in the exclusion list. Check family history, near-duplicates, licenses and the actual Git revisions manually. The example below shows the required manifest shape. Substitute verified values.

```json
{"development_families":["all previously inspected families"],"holdout":[{"family":"unseen-family","repository":"owner/repository","commit":"40 lowercase hex characters","root":"relative-checkout","files":{"src/example.py":"64 lowercase SHA256 hex characters"}}]}
```

```powershell
& $python scripts/blind_review.py runtime/independent --prepare private-manifest.json
# After independent review and archiving both original sheets
& $python scripts/blind_review.py runtime/independent
```

Distribute one blank CSV to each reviewer along with the approved frozen sources only. Never include worker outputs. Each reviewer independently enumerates relevant operations, adding rows as needed. Use the first line and zero-based UTF-8 byte column of the call. Distinguish configuration from sign, verify, exchange, encrypt, decrypt, derive, generate and parse. Use unknown for unresolved roles and none in operation for a reviewed negative, leaving the line, column and role blank. Evidence is mandatory. The accepted vocabulary is in the script.

The comparison reports one-sided calls separately. Role agreement and Cohen's kappa cover shared coordinates only. Undefined values stay null. Archive disagreements.csv before adjudication. A third reviewer must record the reason for each resolution. The utility cannot certify that reviewers worked independently, detect all related repositories or replace adjudication.

### Commercial release decision

Keep the beta restricted to engineering until these checks have supporting evidence.

- Independently frozen holdout, both original sheets, adjudication, one-to-one matching and repeated baseline runs with confidence intervals.
- Human review of migration advice and safety, including negative controls and abstentions.
- End-to-end private deployment with two real accounts, isolation tests, worker interruption and recovery, deletion and restore drill.
- Measured latency under expected load and worst-case file sizes, with job timeouts counted as failures.
- Security review, supported-version policy, approved data handling and an authorized pilot owner.
- Signed release decision and rollback to a previously verified build. No unattended changes to customer code.
