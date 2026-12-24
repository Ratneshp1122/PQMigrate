# PQMigrate • D100R engineering status and completion plan

**Decision — internal evaluation only.** This checkpoint supersedes the D100 development totals. Keep the accepted paper, original fixture labels, D42 site keys, D70s reports and D75 model inputs unchanged.

## What changed

| Scope | Prior | Replay | Interpretation |
|---|---:|---:|---|
| Original 11 repositories | 314/623 | 443/623 (71.11%) | 129 additional inferred roles, 180 unresolved |
| Bouncy Castle fixed sites | 262/517 | 385/517 | 123 additions |
| Bouncy Castle current sites | 1,675/1,930 | 1,798/1,930 | Includes the original sites |
| Bouncy Castle production candidates | 186/186 | 186/186 | Path filter only |
| Vault current sites | 126/219 | 126/219 | Separate repository from the original eleven |
| Vault production candidates | 29/84 | 29/84 | 55 still unresolved |
| Deduplicated exposed pool | 1,922/2,372 | 2,058/2,372 (86.76%) | 314 unresolved, excludes development extension |

The new Java pass links generated pairs through aliases, same-class helpers, JCA/BC consumers, certificate builders, signature and key agreement initialisers. A certificate subject accompanied by a signing builder is represented as certificate identity with secondary signing evidence. Cipher round trips require an encrypt/decrypt data link and comparison with the original input. The Go pass connects X.509 parsing to typed same-package JOSE consumers. These are static inferences. They cannot establish successful use, especially in tests deliberately expecting rejection. Review mixed uses, uncertain issuer/subject roles, exceptions, unknown wrappers, alias escapes and indexed key selections before treating results as correct.

Six fixed gains came from go-jose. Seven more came from Tink outside the fixed cohort. All 136 gains are on paths excluded by the production-candidate heuristic. No previous role or confidence changed in the frozen comparison. The [source-location audit](research/study44/D100R_AUDIT.csv) verifies file and line references, including multiline invocations. It does not validate the inferred meanings independently. Do not send it to blinded reviewers.

The frozen replay returned 44 complete, ten partial, and three size-limit blocks. [Separate diagnostic scans](research/study44/D100R_OMISSIONS.json) recorded the hash and path of every omitted oversized input. They remain partial. The extension recorded 59 complete reports, four partial and seven acquisition failures including original URLs before corrections. Across both sets, 116 distinct repositories returned reports, 102 completed and 27 had eligible sites. A clean run with zero eligible sites is not proof of absence. The extension is development-only and excluded from both the 623-site numerator and independent evaluation.

## D71–D100 status

| Day | Evidence now | Acceptance work remaining |
|---|---|---|
| D71 | Frozen asset, source, revision and CBOM links | Freeze a different, unseen manifest with licences, fork groups and duplicate checks. |
| D72 | Local blind review and adjudication software, two new CSV packets | Collect real answers. Audit prior exposure. Reconcile, adjudicate and seal the final export. |
| D73 | Logistic regression, random forest, gradient boosting and SVM pilot | Repeat on independently labelled development data only. |
| D74 | Frozen CodeBERT, GraphCodeBERT and UniXcoder experiments | Evaluate generalisation. GraphCodeBERT did not use specialised flow inputs. |
| D75 | Graph features and [two-layer AST message-passing experiment](research/study44/D100R_GNN.json) | 40 correct of 68 including rejections, ten false answers on 16 controls. No production use. |
| D76 | Hybrid research inference preserves reported rules | Evaluate advisory hints on unseen families before deployment. |
| D77 | Grouped pilot calibration, selective risk and threshold | Recalibrate with a distinct calibration set. No learned hints cleared the pilot threshold. |
| D78 | Prioritised development review queue | Collect an adjudicated round and evaluate a new model version. Keep random evaluation separate. |
| D79 | Historical Semgrep, ast-grep and CryptoScan comparison, 27 reported, three partial, six failed | CodeQL and Sonar remain unrun. Provision suitable engines and analysis rights, freeze rules, rerun all tools with equal timeouts and file manifests. Preserve failures and logs. |
| D80 | 70% fixed coverage gate met. Broad scan count met. | No adjudicated unseen benchmark. Precision, recall and false advice remain unavailable. |
| D81 | Versioned reference records | Review provider matrix and protocol-specific constraints. |
| D82 | Bounded role playbooks | Expand protocols only with explicit compatibility evidence. |
| D83 | Compatibility checks and blockers | Connect to verified real configuration, certificates and consumers. |
| D84 | Detached ML-DSA-65 adapter tested | Independent integration review and interoperability beyond local fixture. |
| D85 | Standalone ML-KEM-768 establishment tested | Add and validate a specific supported consumer protocol separately. |
| D86 | Local microbenchmarks | Representative load, memory and latency distributions on target hardware. |
| D87 | AST-limited fixture preview, diff and rollback | More supported transformations, provenance and approval flow. |
| D88 | Original and patched contracts, negative tests and restore | Isolated CI for any additional supported application. |
| D89 | Exhaustive gate logic | Authorised human approval and authenticated approval record. |
| D90 | [Local validation](research/study44/D90_LAB.json) | No automatic production application. |
| D91 | Spring Boot, scanner jobs and separate aggregate service | Wire the service handoff, test retries and tenant boundaries end to end. |
| D92 | Leases, parallel replay and three report workers tested | Multi-host scanner failover, overload and duplicate delivery tests. |
| D93 | Incremental flat Python example matches full worker rescan | Generalise to supported package boundaries and compare every incremental result to full scans. |
| D94 | PostgreSQL indexes, deduplication, pagination and graph traversal measurements | Representative tenant queries and retention load. |
| D95 | Restricted child environment, scoped token checks in report CLI | Live IdP, MFA, key rotation, SSO, tenant tests, independent security review. |
| D96 | Metrics, traces, dashboard definitions and alerts | Verify delivery and outage alerts with real collectors. |
| D97 | Fifteen evidence views and updated frozen dashboard build | Authenticated live deployment smoke test and real owner data. |
| D98 | Offline wheels, PostgreSQL 18.7 restore rehearsal and deployment templates | Rehearse full application, queue, artifact and configuration restore on staging. |
| D99 | 1,024 synthetic combinations and 1,902 passing pytest tests | 500 adjudicated real cases, independent evaluation, broader language and interoperability evidence. Six supported semantic language families in the frozen data. |
| D100 | Internal package only | Hold tag and release pending quality, deployment, security, licence and approval checks. |

## Your decisions and next actions

1. **Name two reviewers and one separate adjudicator.** Use the local Reviewer-A-623.zip and Reviewer-B-623.zip files under runtime/d100r. Give each reviewer only their own archive. Ask them to declare exposure, record method, line references, role and uncertainty, then return their own CSV privately. No predictions or combined reports. Use 20 separate practice cases for rubric training before sealing the real assignment. Budget 623 decisions per person for this retrospective audit.
2. **Approve a new evaluation pool.** The current 116 repositories are exposed. Never call the existing 623 cases an untouched benchmark. Pre-register at least 75 unseen repository families from permitted, version-pinned sources. Record forks and duplicate content across prior projects, then separate training, calibration and evaluation. The historical 500 paired submissions remain quarantined until eligibility and adjudication are verified.
3. **Measure recall independently.** Sample complete bounded files or methods independently of scanner output. Both reviewers enumerate all eligible calls, including missed calls, unsupported cases and controls. Seal predictions before gold comparison. Compute raw agreement and Cohen’s kappa on the pre-adjudication records, retain every disagreement and give a written adjudication reason. Target 300 adjudicated real cases for D80, 500 for D99. For false advice, separately judge issued recommendations against a frozen rubric and count incorrect recommendations over all recommendations issued. Report uncertainty and counts. A metric with no eligible denominator stays unavailable.
4. **Provide an authorised staging environment.** A local Docker or isolated Kubernetes environment, test IdP tenant, test application credentials via a secret manager, test telemetry endpoint and an approved non-sensitive repository are sufficient to begin acceptance. Never paste secrets or raw JWTs into chat. Assign an operations owner for restore tests and a security reviewer for access, audit and release controls.
5. **Approve the scope of a trial.** Supply only aggregate JWT buckets and service aliases, ownership, issuer control, retention and compatibility evidence. Identify one verifier and issuer pair plus rollback criteria. The reviewer must sign off before any real change.

## Industry roadmap

| Capability | Working scope | Next proof |
|---|---|---|
| Cloudflare JWT discovery | Local allowlisted aggregate importer | Authorised export adapter, provider field validation, privacy and retention tests. |
| Runtime correlation | Synthetic service, algorithm, issuer and time windows | Demonstrate freshness and drift on an approved application. |
| Cross-package tracking | Bounded Go and Java evidence | Prioritise the 55 unresolved Vault production candidates. Trace real package boundaries and interface implementations. |
| Capability registry | Versioned local records | Obtain supported runtime, protocol and provider versions with expiry. |
| Dependency-aware scheduling inspired by BNB | Prerequisites, cycle grouping and verifier-before-issuer controls | Test a real service dependency map with responsible owners. |
| Phased migration inspired by BitGo | Isolated provider change, gate and rollback | Canary, compatibility matrix, monitoring and recovery under change control. |
| Enterprise readiness matrix | Synthetic layered evidence and unresolved blockers | Connect verified deployment inventory and access control. |
| Continuous monitoring | Repeat imports, fingerprint drift, reopening and telemetry definitions | Scheduled authorised imports, durable event delivery and alert acknowledgement. |

There is no claimed partnership or live vendor deployment. The previous 14–22 weeks was a planning estimate. Re-estimate after reviewer availability, staging access and an initial timed annotation batch. Run review preparation and engineering in parallel. First prioritise missed production uses, then comparable external tools and the service integration. Hold the release until measured role precision reaches 95%, operation recall reaches 85%, and the false-recommendation rate is under 2% on the frozen independent evaluation, with sample counts and confidence intervals.

## Reproduce this checkpoint

From the project root in PowerShell. The private runtime contains the original pinned sources and the separate engine snapshot. Do not replace them with current branch heads. Use the fresh replay command only from a separate workspace without an existing runtime/d100r/engine. The --check option verifies retained results without overwriting the engine.

```powershell
$env:PYTHONUTF8='1'
$py='.\.venv-live\Scripts\python.exe'
$ml='.\runtime\d75-env\Scripts\python.exe'
& $py scripts/replay_d100r.py --check
& $py -m pytest -q -p no:cacheprovider
& $ml -m research80.gnn
& $py scripts/partial_d100r.py
& $py scripts/public_d100r.py
& $py scripts/retry_d100r.py
& $py scripts/review_d100r.py
& $py scripts/publish_d100r.py
Push-Location frontend
npm.cmd run build
Pop-Location
& $py scripts/verify_d100r.py
```

For a new full run, run scripts/replay_d100r.py without --check on the retained inputs before the other commands. The public extension uses previously pinned checkouts. The --fetch option on both public acquisition scripts is for new development snapshots only. Reacquiring current heads creates a different dataset. Rebuild D100R after running any historical D100 packet generator.

[Dashboard](research/study44/D100R_OFFLINE.html) · [Replay](research/study44/D100R_REPLAY.csv) · [Extension](research/study44/D100R_PUBLIC.csv) · [Remaining operations](research/study44/D100R_REMAINING.csv) · [Baseline runbook](D100-RUNBOOK.md)
