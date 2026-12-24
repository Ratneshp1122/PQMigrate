# PQMigrate | D76–D100 and P06–P30 internal engineering report

**Release decision • Hold.** This is a development snapshot for local review. No application deployment, automatic patch, label promotion, new paper result or release tag is authorised by this packet.

## Open the demonstration

Open [the single-file offline report](research/study44/P30_OFFLINE.html). The existing React workspace also has an Evidence link at `/evidence` after sign-in. It loads a frozen, minimised study snapshot. Live account-specific scans remain on the existing analysis pages. The study is compiled into the client bundle, so keep the build internal. Never include customer assets there.

1. Start with the original 314 answers across 623 fixed operations (50.4%). Then show the deduplicated development pool of 1,922 answers across 2,372 sites (81.0%). Expansion changed the mix, particularly the weight of Bouncy Castle. There is no measured increase in fixed-cohort coverage.
2. Open Repositories. The 57 attempts cover 56 repository names. Paramiko appears twice. There were 44 complete matches, 10 partial matches and 3 size blocks. The comparison preserves all prior answers and errors on replayed reports and fails on changed input or engine digests. A blocked source has no denominator.
3. Open Dependency explorer and Migration readiness. The synthetic deployment uses an actual static verification candidate alongside a simulated service with no source link. No customer JWTs are present. Vendor issuance is blocked. Verify clients first. The shared provider can be investigated now.
4. Open Migration simulations and Patch approvals. Show the isolated detached signature adapter, then the independent KEM interoperability check. The TLS rehearsal demonstrates version compatibility and rollback only. It says nothing about the cryptographic group selected.
5. Open Reports and compare hashes. System health reports historical outcomes, not live machine health.

## Engineering record

| Milestone | Implementation and evidence | Boundary |
|---|---|---|
| D76–78 | `research80/hybrid.py` combines rule evidence and UniXcoder classifier output, uses separate grouped calibration folds and ranks 450 review candidates. [Calibration](research/study44/D77_CALIBRATION.json) includes bins, thresholds, selective risk and individual decisions. | 68 parseable developer fixtures and 4 parser failures. No learned hint cleared the threshold. Never promote a model suggestion to a patch. |
| D79 | [Semgrep and CryptoScan](research/study44/D79_INVENTORY.json) and [ast-grep](research/study44/D99_AST.json) use 12 paired snapshots. Manifest hashes must agree before reporting. | Inventory is distinct candidate source lines. Tool rules differ. Partial rows remain incomplete. Timeouts and nonzero exits stay separate from zero hits. CodeQL and Sonar remain unrun. |
| D80 | `lab100/evaluation.py` checks the frozen denominator, reviewers, adjudication, repository families, duplicate locations and source hashes. It computes detection, role and advice metrics with category breakdowns and 1,000 family bootstrap resamples. | No eligible held-out evaluation. The historical 500 pairs lack adjudication. A flag cannot prove human independence. Inspect signed provenance and freeze the unseen split before scoring. |
| D81–83 | [Rules](../lab100/rules.json), role predicates and twelve compatibility checks. Missing provider, key distribution, wire compatibility, consumer or rollback evidence blocks the preview. | Local scope only. RSA key transport is never directly replaced by a KEM. SLH-DSA and protocol migration are reference-only. |
| D84–86 | [Laboratory](research/study44/D90_LAB.json) records processor, versions, CPU time, median elapsed time, process RSS and sizes. ML-DSA-65 signature was 3,309 bytes. ML-KEM-768 ciphertext was 1,088 bytes. | 20 in-process samples per operation. No throughput guarantee, hardware certification, compliance attestation or production TLS claim. |
| D87–90 | [Diff](research/study44/D90_FIXTURE.diff) changes a selector and pinned dependency in the exact packaged fixture. Original, modified and restored contracts, compilation, negative tests and interop run in temporary storage. All 1,024 PatchGate combinations are checked in one test. | Prewritten provider adapter. No general code rewriter. No real user approval. The standalone KEM is not a second automatic transformation. |
| D91–92 | Existing Spring Boot API, RabbitMQ notifications and leased scanner workers remain authoritative. A separate PostgreSQL report queue consumes aggregate handoffs, with deduplication, backpressure, expiring tickets, three attempts and a dead-letter state. | Operator submission is explicit. The report service does not replace the scanner queue or provide an automatic Spring event bridge. |
| D93–94 | [Refresh result](research/study44/D93_REFRESH.json) compares actual worker outputs on a flat Python module fixture. Reverse imports invalidate transitive callers. Unknown import dispatch falls back to full analysis. PostgreSQL indexes, cursor pagination, deduplication, retention and historical results are exercised. | Incremental mode is experimental. No cross-language guarantee or dedicated graph database recommendation. |
| D95–96 | Analysis subprocess inherits a small environment allowlist. Report CLI validates issuer, pinned public key, audience, expiry, MFA claim, role and tenant. Append-only journal triggers, structured logs, OpenTelemetry spans, Prometheus counters and a Grafana configuration are included. | Local issuer tests only. Production SSO login, key rotation, independent audit storage, database grants, live telemetry export and alert delivery still need operator validation. |
| D97–98 | Fifteen dashboard views, isolated PostgreSQL dump/restore and schema rollback, offline Python wheels, Compose and Kubernetes configurations. | Docker Desktop unavailable during rehearsal. No running cluster, production restore, Spring database backup or end-to-end production failover was verified. |
| D99–100 | [Synthetic matrix](research/study44/D99_MATRIX.json), [replay](research/study44/D80_REPLAY.csv) and [release decision](research/study44/D100_STATUS.json). | The RC identifier is reserved only. Independent cases, breadth, approvals and operational readiness remain below target. |

## How to reproduce locally

Start PowerShell in the existing project root with the frozen D70s engine, source material, D75 features and the two project environments. Keep the private inputs out of any public archive.

```powershell
$env:PYTHONUTF8 = '1'
$py = '.\.venv-live\Scripts\python.exe'
$ml = '.\runtime\d75-env\Scripts\python.exe'
& $py scripts/replay_d75.py --80
& $ml -m research80.hybrid
& $py -m lab100.matrix
& $py -m lab100.refresh
& $ml -m lab100.graph_bench
& $py -m pytest -q -p no:cacheprovider
& $ml -m unittest lab100.checks research75.review_checks research75.model_checks
& .\runtime\d99-ast\Scripts\python.exe -m lab100.ast_inventory
.\scripts\d90.ps1
```

Use ast-grep-py 0.51.4 for the third inventory tool. From WSL in the same directory, supply the pinned archive and Semgrep environment using `D79_CRYPTOSCAN` and `D79_SEMGREP`. The comparison requires Python 3.13, Semgrep 1.183.0 and CryptoScan 1.5.0. The script verifies the release archive digest. External scanners see only materialised sources. Do not execute target projects.

```bash
python3.13 -m research80.external
(cd runtime/d100/wheels && sha256sum -c ../../../lab100/wheels.sha256)
python3.13 -m venv /tmp/pqmigrate-rehearsal
export LAB_PY=/tmp/pqmigrate-rehearsal/bin/python
"$LAB_PY" -m pip install --no-index --find-links=runtime/d100/wheels -r lab100/requirements-wsl.txt
"$LAB_PY" -m pip check
"$LAB_PY" -m lab100.validate
bash lab100/dbtest.sh
```

Use PostgreSQL 18 binaries via `PG_BIN` and OpenSSL 3.6.2 with both local providers available. The test creates an isolated, temporary Unix-socket database, restores a logical dump to a second database, compares all four tables and stops the server. Only simulated records reside there. The local disk retains the temporary test database and dump. Benchmark timing and ephemeral keys change on each run. No private key or shared secret is exported.

Back in PowerShell, regenerate the demonstration after lab and external results exist.

```powershell
& $ml -m lab100.industry
$study = 'docs/research/study44'
& $ml -m lab100.aggregate "$study/P06_REGISTRY.json" "$study/P06_AGGREGATES.json" runtime/d100/example.json --as-of 2026-12-24T12:00:00Z
& $py -m lab100.packet
Push-Location frontend
npm.cmd run build
Pop-Location
& $py -m lab100.verify
```

The aggregate command creates a new output file. Supply a fresh name on reruns. Use `--previous` with the last hashed snapshot to detect changes and reopen affected services.

## Prototype evidence flow

| Steps | What to inspect |
|---|---|
| P06–08 | [Service registry](research/study44/P06_REGISTRY.json) and [example aggregate](research/study44/P06_AGGREGATES.json). Only service and optional issuer pseudonyms, algorithm, count, start and end are permitted. Reject unregistered IDs, additional fields, inverted windows, future time, overlapping counts and duplicate JSON keys. No raw tokens, payloads, keys or live traffic. |
| P09–11 | [Observation edges](research/study44/P30_DEMO.json) are separate from action dependencies. Application owners validate consumers. Issuers own signing changes. Missing control evidence remains unresolved. |
| P12–17 | Exposure, retention, compatibility, owner and rollback requirements are explicit. Cycles are grouped and their dependants are blocked. Step order includes only unblocked work. A verified event requires a matching test record and current fingerprint. The example history is simulated. |
| P18–22 | The same two demo services are compared under three evidence conditions. One has a static verification candidate. Two have configuration and aggregate observations. The additional runtime-only lead never enters the static score. |
| P23–26 | Memory BIO handshakes use an ephemeral local certificate. TLS 1.3 succeeds, TLS 1.2-only client fails against the stricter configuration and TLS 1.2 works after restoration. The offline report contains no external script dependencies. |
| P27–30 | Reimport the same buckets, then pass an empty list. Compare `reopen`, before/after evidence fingerprints and blocked issuance. The packet verifier compares replay rows, the frontend bundle, reports and HTTP-served offline content. |

An operator must establish the service-to-source mapping and evidence window. There is no automatic live Cloudflare connection. The prototype does not prove which code handled a particular token. A repeated provider fingerprint is not proof of successful deployment.

## Evaluation and limits

The generated regression matrix varies operation, import style, receiver evidence, alias depth, branch and multiline formatting. A frozen baseline produced 64 typed answers, 192 abstentions and 768 correctly withheld negative controls. The isolated alias variant passed all 1,024 expectations. These are related examples. The experimental resolver is deliberately limited to one annotated parameter and up to two simple assignments. Dynamic dispatch, reassignments and conditional-only assignments are not accepted. These results cannot be counted as independent review or real-code improvement.

To score future independent work, prepare a separate directory with sealed JSON files. Restrict access to reviewer records. `python -m lab100.score seal.json cases.json predictions.json metrics.json` writes a new result. The seal contains case_sha256, prediction_sha256, ids and additional_exposed (all other development families, repositories and source hashes). Review the seal externally before use. Cases include id, repository, family, commit, path, line, column, source_sha256, split (unseen), category, present, gold, reviewers (two independent IDs), adjudicator, audit_ref, independent_blinded_humans and valid_advice. The latter must be judged independently after predictions freeze. Predictions contain exactly id, detected, failed, answer (null for unknown) and advised. Use one row per adjudicated site, including controls and parser failures.

Precision divides true operation detections by flags. Recall divides them by present operations. Role precision counts correct answers over all answers, including incorrect answers on negatives. Coverage counts answered positive sites over all positives. End-to-end correctness counts correct roles over all positives. False advice uses recommendations issued as its denominator. Unavailable metrics remain null. The independent gate conservatively requires 75 repository families, 300 reviewed cases, 95% role precision, 85% operation recall, less than 2% false advice and 70% original coverage. D99 additionally requires 100 repositories, 12 ecosystems and 500 independently reviewed cases. Reconfirm thresholds against the research protocol before any publication.

## Report service operations

The Spring application and scanner do not require the reporting extension. The extension accepts a trusted operator export from the existing scanner and queues an aggregate for PostgreSQL workers. It excludes source and credential fields. Set DSN_FILE to a private database connection file and SPOOL to an existing isolated directory. Run `python -m lab100.ops init` as schema owner on an empty dedicated database. Provide separate, least-privileged identities to clients and workers. Never give a worker DDL privileges. Deploy each tenant with independent credentials, schema and spool. An append-only trigger does not constrain the database administrator.

The CLI expects an issuer-signed access token on standard input for submit, history and retention. Configure ISSUER (HTTPS), AUDIENCE and IDP_KEY (pinned PEM public key file). It accepts RS256 and requires tenant, subject, MFA and role claims. Operator commands use `python -m lab100.ops` followed by one action.

| Action | Permission | Result |
|---|---|---|
| submit report.json | operator | Queues aggregate counts and returns an idempotent job ID. |
| history [cursor] [limit] | reader | Returns descending pages up to 100 records. |
| retention days | admin | Expires completed database records and unreferenced aggregate blobs. Manage spool expiry separately. |
| worker | Dedicated database identity, TENANT and read-only spool | Acquires a 90-second lease. A third failure is terminal. Prometheus metrics use port 9108. |

The aggregate service counts scanner records with a known operation. Its per-job totals may differ from the deduplicated research cohort. Never merge those denominators. The inventory graph benchmark traversed 74 family nodes ten times each on the current graph. [Traversal measurements](research/study44/D94_GRAPH.json) do not justify a separate graph database at this scale.

Validate Compose with REPORT_TENANT, REPORT_SPOOL and REPORT_DSN_FILE set. Deployment configuration lives in [deployment/d100](../deployment/d100). Load the base and monitoring images separately for air-gapped use. Provide cluster secrets and a tenant-specific volume before applying Kubernetes resources. Configure an OTLP collector and import the Grafana dashboard against the Prometheus source. The manifests are for rehearsal. A live rollout needs approved pinned images, ingress restrictions, a tested identity provider and a security review.

## Distribution

The internal ZIP under runtime/d100 includes the change set, results and a SHA-256 manifest. It is an overlay on the current workspace. It omits external repositories, private labels, historical scanner dependencies, wheels, tokens and model weights. Keep the local wheel directory alongside its checksum file for offline reinstallation. No GitHub push, customer deployment or public release was performed.
