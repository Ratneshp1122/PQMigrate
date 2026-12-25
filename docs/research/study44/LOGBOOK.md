# Study logbook

## 2026-11-02 — S44-000 — Study opened
- User authorized four iterations of eleven real repositories and an ongoing feature/change log.
- Verified 44/44 remote repositories and pinned exact commits; 22 Python and 22 Go, by intended analysis language (repositories may contain other languages).
- Preserved the prior audit, 500-row agreement figures and separate Semgrep fixture evidence. These are not new real-code results.
- Prepared manifests, backlog and append-only change-event ledger.
- Completed scans in this study: 0/44. Batch 1 status: acquisition and common-harness preparation pending.
- Existing implementation: exact RSA JWT algorithm allowlist and keyword-key support verified by 24 targeted tests. Semgrep custom fixture setup passed at semgrep-run4; not a broad semantic baseline.
- Next: acquire batch 1 at pinned revisions, inspect licenses, freeze source snapshot and normalize identical file scope across engines.

## Entry template for subsequent updates
Date / event ID / batch / source snapshot before and after / affected backlog IDs / evidence links / tests and commands / results and limitations / regression status / remaining work. Record implementation completion separately from proposal and verification. Never delete an unsuccessful attempt.

## 2026-11-02 — S44-001 — Multilingual selection adopted
- User approved replacing the Python/Go-only selection before Batch 1.
- Version 1 manifest, checksum, CSV, selection script and all study documents archived under experiments/study44/versions/v1/.
- Version 2 verified 44/44 remotes: 10 Python, 10 Go, 8 Java, 8 JavaScript/TypeScript, 8 Rust; four batches of eleven.
- Retained 20 repositories with their existing pins; replaced 24 slots with newly pinned targets.
- Updated active manifests, batch records and capability backlog. Java/JS/TS/Rust semantic support remains not implemented.
- Completed scans: still 0/44. No results, historical labels or original evaluation protocol were changed.
- Next: inspect Batch 1 licenses and sources; establish shared file selection and explicit unsupported-language accounting before scans.

## 2026-11-02 — S44-B01-START — Initial acquisition and scans started
- Preserved current source copy and per-file hashes under review-artifacts/study44/batch01-initial/source/ and source-hashes.json.
- Started exact-commit acquisition of all eleven version-2 Batch 1 targets into study44-workspace outside the implementation checkout.
- Target code is not installed, imported or executed. Source/license files and exclusions are recorded.
- Initial execution matrix: PQMigrate and custom Semgrep rules on Python/Go; Java, JS/TS and Rust semantic analysis unsupported. CryptoScan is pending a pinned executable. No accuracy claims.
- This is an initial development observation run, not a completed all-engine comparison or closed iteration. Do not tune the analyzer before these baseline outputs are preserved.

## 2026-11-06 — S44-B01-RESULT — Initial observations and dispatch repair
- Finished eleven exact-commit acquisitions; five supported repository scan pairs, six explicitly unsupported language cases.
- Generated comparison-unscored.json and engineering-review-queue.csv; no independent accuracy scoring.
- Opened S44-015 for minority-language suppression; fixed threshold dispatch. Ten targeted tests passed.
- Replayed the same five supported targets from a new source snapshot. Cryptography: 243 -> 248 files, 116 -> 119 records; other four counts unchanged, no reported errors.
- Batch 1 remains open: Java/JS/TS/Rust discovery, CryptoScan, normalized matching and gold adjudication pending.

## 2026-11-09 — ICRFCS147-SIXDAY — Camera-ready priorities scheduled
- Recorded six-day execution plan for November 9-14, with November 15 submission contingency.
- Priority: random-payload inference, verified PS256/identity safeguards, actual external comparison, independent 72-case review, bounded Go/planner evaluation and persistent artifact citation.
- New experiments remain planned; no new accuracy or DOI is claimed by scheduling them.
- Full 44-repository optimization, 954-candidate review, broad multilingual semantics, UI and transformations continue after the camera-ready window unless directly needed for a reviewer experiment.
- Details: docs/research/ICRFCS147_SIX_DAY_PLAN_2026-11-09.md.

## 2026-11-16 — S44-B01-TRIAGE — Comparison ledger and Go review
- Added review-artifacts/study44/batch01-triage/comparison-ledger.csv with all 954 preserved Semgrep candidate rows, plus repository-coverage.csv with the pinned revisions and scan status for all eleven repositories.
- Linked each candidate to non-import findings on the same file and line in the post-dispatch PQMigrate replay. Thirteen rows have a same-line signal. Same-line signals are provisional and exclude PQMigrate-only sites from this Semgrep-seeded ledger.
- Verified four crypto/rsa call sites against the frozen file hashes in golang-jwt/jwt. The PKCS#1 v1.5 and PSS sign and verify calls are absent from the historical report, post-dispatch replay and fresh current-checkout report. Both source files have import leads. The remaining 950 rows await source review.
- Ran cli.py scan on the staged golang-jwt scope with JSON output. It produced 14 findings and no reported errors. Exit 1 indicated findings. tests/test_go_semantic.py passed 18 tests, with a warning that the pytest cache directory was unwritable.
- Next regression case: a JWT method with a typed RSA local assigned by a guarded comma-ok type assertion, followed by a package-bound sign or verify call. Check the scope and receiver evidence before widening the resolver. The six Java, JavaScript/TypeScript and Rust scopes and the CryptoScan run remain pending.

## 2026-11-16 — S44-B01-RSA-LOCALS — Go RSA signing and verification
- The resolver now uses directly declared, function-body RSA pointer types to link package-bound RSA sign and verify calls. Assignments preserve Go static types. Recognised shadowing invalidates the tracked binding conservatively.
- Added scanner-level regression coverage for a comma-ok assertion and a type switch, plus a shadowed-key control. The Go semantic and CLI contract suites passed 24 tests.
- Replayed the same pinned golang-jwt/jwt scope. The report gained exactly four signature operations at rsa.go:65, rsa.go:88, rsa_pss.go:103 and rsa_pss.go:127. All fourteen existing observations remain. Both fresh reports cover 46 files and report no errors.
- Evidence: review-artifacts/study44/batch01-triage/golang-jwt-rsa-local-fix.json. This was a development replay on a repository used to diagnose the gap.
- Graph refresh attempted with graphify update .; the executable is unavailable in this environment.

## 2026-11-16 — S44-B01-GOJOSE — Source-backed review of Go candidates
- Checked all eight queued go-jose/go-jose candidates and two adjacent RSA calls. Verified the source hashes for asymmetric.go and crypter.go against the acquisition ledger.
- A fresh 73-file scan reports no errors and detects all ten calls. The roles of four sign/verify calls match the source. Six RSA wrap/unwrap calls are present with unknown roles. Recipient handling and the use of recovered keys by the content cipher support key transport during source review.
- Both adjacent calls, EncryptPKCS1v15 and DecryptPKCS1v15SessionKey, were absent from the frozen Semgrep candidate queue at those lines. The review is diagnostic and uses a targeted sample.
- Evidence: review-artifacts/study44/batch01-triage/go-jose-source-review.csv and go-jose-current.json. All twelve Go rows in the original 954-row queue now have source reviews across the batch artifacts. The frozen comparison ledger retains its earlier state.
- Next fixture: connect RSA wrapping to the recipient encrypted-key field and the content cipher. Include controls that name an arbitrary byte buffer cek or encrypt random bytes without downstream role evidence.

## 2026-11-16 — S44-B01-SESSION-KEY-API — Direct Go key transport evidence
- Recognised the package-bound crypto/rsa DecryptPKCS1v15SessionKey contract when the RSA private key is tracked and all four arguments are present. Generic RSA decrypt calls retain their existing uncertainty. The Go API documents that it writes recovered session-key material to a caller-supplied buffer when valid.
- A JWE-shaped regression contrasts the dedicated unwrap call with generic OAEP assigned to a variable named cek. The report test confirms both paths still require human intervention. Updated its prior expectation that both roles were unknown. The Go semantic and CLI suites passed 25 tests.
- The pinned go-jose replay covered the same 73 files with 87 findings and no errors. The sole operation/role change was asymmetric.go:249 from decrypt/unknown to decrypt/key_transport. Evidence: review-artifacts/study44/batch01-triage/go-jose-session-key-api-fix.json.
- The other five reviewed calls still need evidence linking the recipient and payload-cipher paths. The graph refresh command was attempted; graphify remains unavailable.

## 2026-11-16 — S44-B01-CONTENT-KEY — Bounded key-flow and multilingual comparison
- Added a JWE-shaped Go fixture and mapper support for a direct same-file helper whose body returns crypto/aes.NewCipher on its key parameter. The resolver links that evidence to adjacent RSA wrap/unwrap statements. The mismatched-buffer and shadowed-helper controls remain unknown. The Go semantic and CLI contract suites passed 26 tests.
- Verified every staged Go file against the acquisition ledger before comparing replay outcomes. Pinned go-jose and golang-jwt yielded 87 findings across 73 files and 18 findings across 46 files, respectively, with no scan errors or operation/role changes versus the prior fixes. The five go-jose roles remain unknown because these real paths need interface dispatch and cross-file evidence.
- Reconciled all 942 Python candidates with pinned source and original Semgrep spans. 912 matched exact Python AST call spans, with 30 needing anchor review. Source-reviewed nine PyJWT algorithm sites. Four RSA signature operations match, four ECDSA/EdDSA operations lack call findings, and one is an HMAC wrapper. Remaining Python rows lack semantic adjudication.
- Initial Semgrep installation had incompatible dependencies. Installed Semgrep 1.183.0 in a temporary Kali environment, validated three custom multilingual discovery rules, and ran the six Java, JavaScript/TypeScript and Rust repositories. The full Bouncy Castle run timed out on the mounted filesystem and completed on a verified WSL-local copy. Together with the five preserved Python/Go runs, all eleven scopes have Semgrep reports with zero reported errors.
- Verified the Linux CryptoScan v1.5.0 release archive against the published checksum. It produced valid JSON reports on ten of eleven pinned scopes. The mounted and locally staged Bouncy Castle runs timed out. Availability of a report is recorded separately from the exit code. CryptoScan, Semgrep and PQMigrate have different file exclusions and finding definitions. File/line overlap remains a locator.
- Evidence: review-artifacts/study44/batch01-triage/repository-coverage-updated.csv, python-anchor-triage.csv, pyjwt-source-review.csv, the preserved raw engine logs and both Go replay files. The lexical inventory is separate from Semgrep and CryptoScan. The new held-out evaluation protocol is in HELD_OUT_EVALUATION.md. The current repository list is development-only, and independent held-out labels are pending.
- Graph refresh attempted; the graphify executable remains unavailable.

## 2026-11-16 — S44-B01-JWE-DISPATCH — Reviewed concrete recipient paths
- Recorded source-backed dispatch, recipient flow and content-cipher evidence for the five remaining Go JWE roles in review-artifacts/study44/batch01-triage/go-jose-interface-dispatch-review.csv. Both participating source files match the pinned acquisition hashes.
- Sender path: the RSA public-key factory installs the concrete encrypter in the recipient's interface field. The generic encrypter passes the same generated key to the recipient and content cipher. The RSA wrapper stores the result in encryptedKey.
- Receiver path: the private-key type switch creates a concrete RSA decrypter. It unwraps encryptedKey. Single- and multi-recipient callers pass the returned bytes to the content cipher.
- The current CLI still reports unknown on all five sites. This is reviewed development evidence. The first automatic slice is the decryption path: resolve the factory return and interface call, preserve the concrete RSA branch, and link its first return value to the content cipher before attempting the stored-interface sender path.

## 2026-11-16 — S44-B01-JWE-RECEIVER — Cross-file receive path
- The directory scanner now supplies bounded same-package context for Go RSA findings. The receiver resolver links a concrete RSA factory branch, an encrypted recipient-key field, the direct OAEP return, and a consumer of the recovered key in the AES-backed content cipher. The report keeps the resulting advice behind human review.
- Added a two-file regression with a linked flow, a different cipher argument, and an unresolved factory. The last two cases remain unknown. Go semantic and CLI contract tests passed 27 cases.
- Compared fresh reports to the previous replays. go-jose changed exactly two roles at asymmetric.go:254 and :257 from unknown to key_transport. The 73 scanned files and 87 findings remained consistent. golang-jwt's 46 files and 18 findings produced no operation or role changes. Both scans reported no errors.
- Evidence: review-artifacts/study44/batch01-triage/go-jose-receiver-flow.json and golang-jwt-receiver-flow.json. The three sender paths remain unknown. The rule is bounded to the supported recipient and content-cipher source shapes. Graph refresh was attempted but graphify was unavailable.

## 2026-11-16 — S44-B01-SENDER-AND-PY-SIG — Sender mapping and Python signatures
- The Go mapper now recognises the bounded JWE sender structure: a public-key factory installs the concrete RSA recipient, the wrapper stores the RSA result as the encrypted recipient key, and the same content key is passed to the payload cipher. Cross-file controls with a different cipher key or an unresolved concrete factory abstain.
- The Python scanner emits ECDSA and EdDSA sign/verify operations when source annotations and imports establish the key type. The supported public-key conversion preserves an Ed25519/Ed448 union without choosing a variant. Rebinding, an untyped receiver and a conversion in a different branch have regression controls.
- The five supported repository scans produced reports without errors. Exactly three go-jose sender roles changed to key_transport; the two receiver roles are preserved. PyJWT gained exactly four confirmed operations and retained its previous observations. No operation/role changes occurred on golang-jwt, Paramiko or Cryptography. The per-site comparison is saved in final-semantic-replay/delta.json in the Batch 1 triage directory.
- Reconciled the remaining 30 Python anchors by verifying that Semgrep spans add only matching outer parentheses around a unique AST call. The 942 original candidates are now source-anchored. Source-reviewed eight Paramiko sites and recorded eight missing calls involving member keys and packet cipher engines. Together with the nine PyJWT sites, 17 Python candidates have source reviews; the other 925 still await semantic review.
- Replayed CryptoScan v1.5.0 by Bouncy Castle module after the full-run timeouts. All 15 modules produced JSON reports, covering 8,199 files compared with 8,301 staged. The default CryptoScan scope differs from the study scope. Raw results and counts are in bouncy-cryptoscan-shards/summary.json.
- Fixed Windows native paths in the external-triage overlap check. The stricter SARIF URI handling and root containment check remain in place. The targeted scanner, Go semantic, CLI and triage suites passed 41 tests. Graphify was still unavailable.
- Held-out evaluation remains pending a separate repository lock and independent adjudication.
- Full suite with loopback access finished with 148 passing and two failing tests. D17's website sample scan ID differs from the current fixture manifest. D18's historical test expects protocol context accuracy of 1.0 but the current replay reports 0.75. Neither failure was changed by updating expectations in this iteration.

## 2026-11-18 — S44-QUALITY-BASELINE — Repair stale verification expectations
- Added the missing scripts/sync_sample_summary.py regeneration command and regenerated the website summary from the checked-in three-fixture report. The source report and its experimental results were retained.
- Investigated D18's two protocol mismatches. sig-jwt-004 and sig-jwt-008 request lowercase rs256, which the current resolver and its existing safety tests reject. Replaced the perfect-accuracy expectation with explicit mismatch accounting and a check that protocol masking changes only the protocol output. Original corpus labels remain available for audit and yield protocol accuracy 0.75 on the labelled subset.
- Ran website, D18 and typed-parameter suites with 17 tests passing. The full suite then passed all 150 tests in 20.59 seconds with loopback available for dashboard and interoperability tests.
- Next source-analysis gap remains instance-member identity in Paramiko. Its keys are loaded in other methods and its packet ciphers arrive through setters, so method names alone do not establish receiver identity.
- Attempted graphify update .; the executable remains unavailable.

## 2026-12-10 - S44-PYNACL-MEMBER - Bounded instance verification
- Added a class-local source-shape summary for members initialized by imported PyNaCl SigningKey/VerifyKey constructors in __init__. Compatible None initialization is allowed. Unknown writes, deletion, dynamic setattr/delattr, provider shadowing, receiver rebinding and deferred nested-function initialization refuse the field. Immediate instance methods can consume this evidence; nested functions and unrelated classes do not inherit it.
- This does not resolve arbitrary helper returns, inheritance, external member mutation or general points-to flow. Paramiko signing-key helper flow, ECDSA decoding, RSA member loaders and packet cipher setters remain open engineering work.
- Replayed the staged Paramiko scope: 70 files, 23 findings, no errors, versus the previous recorded 22 findings. The recovered site is paramiko/ed25519key.py:211, self._verifying_key.verify, inferred as an Ed25519 signature verification. Advice retains manual-review blockers and patch_available=false. This is development evidence, not independently labelled accuracy.
- Added six regression tests covering positive constructor/alias cases and refusal boundaries. Initial CLI checks exposed the existing Windows console encoding requirement; reran with PYTHONUTF8=1. Final full suite: 156 passed in 22.31 seconds.
- Replay artifact: review-artifacts/study44/batch01-triage/member-key-20261210/paramiko-replay.json. SHA-256 of staged ed25519key.py: eca56d508bd14ddcb346e02363eeb5476adb4345f4bab96271ff800b772c7907. The staged scan report has no Git source_commit, so retain this hash and the original acquisition ledger rather than claiming this is a clean-checkout release replay.
- Graph refresh was attempted conditionally; graphify is still not installed. No frozen pilot labels or held-out cases were changed.

## 2026-12-12 - LIVE-DASHBOARD - Spring control plane and independent worker
- Implemented durable asynchronous scan submission, authenticated worker claims, attempt leases, bounded recovery, cancellation, persisted progress replay and idempotent canonical-result acceptance. API responses and dashboard queries enforce scan ownership. Placeholder patch/rollback success responses were replaced with advisory-only rejections.
- Connected the existing Python/Go scanners, resolver, planner and exporters through a separate Python worker. Added Go per-file progress without changing its role inference. Acquired bounded read-only source copies, captured content manifests, preserved decision traces and added bounded source excerpts for inspection.
- Built the React evidence dashboard with actual job events, findings, role/decision distributions, filtering, source hashes, blockers and JSON/SARIF/CBOM downloads. Fixed loopback browser-origin access; registration no longer seeds a default administrator.
- Verified the local persistent-H2 flow on Paramiko (70 files, 23 findings, zero errors) and PyJWT (26 files, 23 findings, zero errors). The recovered Paramiko ed25519key.py:211 verification is present. A three-file synthetic demonstration returns four findings and COMPLETE_WITH_ERRORS for intentionally malformed source. These are engineering checks, not independent accuracy estimates.
- Python suite: 158 passed with PYTHONUTF8=1. Java suites: 15 passed, including ten application integration cases. Frontend production build passed. Original scaffold database preserved; the local review profile has its own database. Raw evidence is under review-artifacts/live-dashboard-2026-12-12/.
- PostgreSQL/RabbitMQ container profile and deployment scripts added; runtime integration outcome will be recorded separately after validation. No frozen pilot labels or held-out study results were modified. No public hosting or general automatic PQC transformation claim.
- No graph existed. Graphify was not installed, so graph refresh could not run.

## 2026-12-12 - LIVE-DASHBOARD-CONTAINERS - Full stack verified
- Started and verified all five Compose services: React/Nginx frontend, Spring API, PostgreSQL, RabbitMQ and independent Python worker. Frontend is loopback-only at port 5174; the prepared API mapping uses port 18080.
- Reproduced Paramiko (70 files, 23 findings, zero errors), PyJWT (26 files, 23 findings, zero errors), and partial-analysis fixtures (three files, four findings, one explicit syntax error) through the actual frontend proxy. SSE and all three report downloads were checked. Paramiko's source snapshot digest matches the local-H2 replay.
- Replaced timezone-ambiguous job/event times with UTC instants and tested the explicit Z suffix. The frontend proxy uses Docker service DNS resolution and disables SSE buffering. Final Java checks still pass all 15 tests; frontend container build passed. The H2 development processes were stopped after validation to leave the complete container demonstration running.
- Raw container results, event streams, exports, test logs and source hashes are in review-artifacts/live-dashboard-2026-12-12/. No secrets or account files were included. The original scaffold database is unchanged in Git.

## 2026-12-13 - INTERFACE - Editorial landing and evidence workspace
- Added a public scroll-driven introduction with an exploded CSS 3D analysis model, four labelled workflow chapters and an explicit review/validation boundary. Existing authenticated overview moved to /overview; scan and evidence routes are retained.
- Applied an ivory/olive/brass palette, serif headings, professional labels, consistent charts and a quieter workspace. Added narrow-screen layouts and static complete chapter content for reduced-motion preferences. Split workspace routes into lazy-loaded chunks.
- Fixed expired-session navigation in the UI while preserving server authentication and visible login errors. No analyzer or research labels changed.
- Frontend builds passed locally and in Docker. Browser verified landing, chapter transitions, mobile layout, sign-in, actual charts, finding filters and Paramiko source evidence. Fresh real-code replay: 70 files, 23 findings, zero errors; live events and all three exports passed. See docs/design/INTERFACE_2026-12-13.md.
- Graphify was unavailable; no graph existed before the change.

## 2026-12-13 - IMMERSIVE-WALKTHROUGH - Continuous camera journey
- Replaced the exploded-card walkthrough with a perspective-camera Canvas scene. Scroll zooms through source code and the highlighted call, follows role/construction evidence, enters a binary corridor, and reaches an illustrative migration agent and lattice-inspired proposal.
- Added signature and key-transport example tracks, RSA operation labels/formulae, a visible agent-driven proposed-interface change, depth/navigation controls, ambient-motion pause and reduced-motion static descriptions. No target code or cryptographic algorithm is executed by this illustration.
- The state-space scene is explicitly conceptual and does not claim a Hilbert-space encryption construction or actual patch application. Real scanner results and advisory gates are unchanged.
- Local frontend build and final Docker frontend build passed. Browser verified code magnification, internal construction, binary corridor, robot transition to ML-DSA or ML-KEM+AEAD, final proposal, track selection and mobile framing. No browser console errors were observed.
- The landing tab is left at the beginning of the dive at http://127.0.0.1:5174/#workflow .

## 2026-12-13 - PUBLIC-REPOSITORIES - URL submission and live acquisition
- Made Repository URL the default New analysis flow, with optional branch/tag and a separate Prepared snapshots tab. Added Spring request validation, durable source/ref storage, worker handoff and readable API errors. Public HTTPS GitHub, GitLab and Bitbucket repository roots are accepted; private/authenticated and self-hosted repositories remain outside this interface.
- Added bounded shallow Git acquisition with noninteractive credentials, hooks/submodules/redirects disabled, process timeout, size checks and retained diagnostics. Target code is never executed. Exact source commit and canonical repository URL are retained in report provenance and shown in the dashboard. The worker image now uses official python:3.12-bookworm with its included Git, avoiding a separate slow package-mirror installation.
- Explicitly record retained out-of-scope languages and unsupported-only repositories as partial/error analysis. This change does not expand semantic accuracy beyond supported Python/Go analysis or establish complete cryptographic coverage.
- Tests: 186 Python tests passed; Java suites passed 18 tests (13 live-flow, 2 bridge, 3 service); frontend production build and all application images built. Existing unrelated dirty-file whitespace warnings were left untouched. Graphify was unavailable and no graph existed before this task.
- Deployed the five-service local stack. Browser submission #8 cloned golang-jwt/jwt, displayed 49 files and 18 findings, source commit fbcecfe98dc2c57aade2cf21eea0ff1e757ae201, and actual rsa.go:65 signature verification evidence. Role answers were 4/18 reported findings, explicitly descriptive rather than ground-truth accuracy.
- Independent integration replay #9 confirmed COMPLETE, 49 files, 18 findings, zero analysis errors, live events and matching JSON/SARIF/CBOM exports. Prepared Paramiko regression #10 retained 70 files, 23 findings, zero errors, live events, exports and ed25519key.py:211 verification evidence. Evidence: review-artifacts/public-repositories-2026-12-13/. No frozen research labels, held-out partitions or paper metrics changed.

## Go ECDSA discovery and role resolution
- Added Tree-sitter recognition of direct crypto/ecdsa Sign, Verify, SignASN1 and VerifyASN1 calls under standard and aliased imports. Skip ambiguous alias bindings and nested closures. Preserve direct inference through the directory-level recipient pass.
- Development replay of golang-jwt/jwt fbcecfe98dc2c57aade2cf21eea0ff1e757ae201 inspected 49 files and produced 20 findings (previously 18). Verified ecdsa.go:83 verify and :111 sign, both CLASSICAL-SIGNATURE-001, with :5 still unresolved. Report in runtime/ecdsa-replay2/report.json. This is a development regression check. Held-out accuracy remains pending.
- 187 tests passed with PYTHONUTF8=1. Rebuilt the Docker worker image. Dashboard stack was stopped. Graphify CLI unavailable.
- Remaining work includes wrapper resolution, finer scope tracking and independent evaluation.

## D21-D29 development checkpoint - Go wrapper evidence
- Dashboard separates import leads, operation candidates, linked operations and role answers. Worker adds bounded Java and JavaScript analysis, manifest edges, operator-defined risk context and per-owner platform caching for Java/JS. Private checkout access uses an operator catalog. Full incremental coverage and enterprise pilot verification remain pending.
- D23 now traces same-file Go calls to single-return helpers around resolved Ed25519, ECDH, X.509 and ECDSA operations. Caller locations are evidence only. Shadowed names and nested closures are excluded. Cross-file wrappers, chained calls and general interface dispatch remain open.
- Regression in tests/test_platform_replay.py checks a direct caller, a shadowing parameter and a closure with unchanged linked counts. 188 Python tests passed with a pytest cache permission warning.
- Development replay of runtime/repository-host-smoke/repository in runtime/d23-replay produced 49 files, zero errors, 17 import leads, 1 candidate and 21 linked operations (8 signature roles and 13 unknown). Role coverage 8/21. No independent accuracy claim. No held-out labels changed.
- Graphify update attempted but CLI unavailable. Next evaluate ambiguous bindings across files using development fixtures and preserve uncertain outcomes. D30 independent benchmarking and commercial release gates remain open.

## D23 - Cross-file Go wrappers and interface evidence
- Implemented bounded same-directory, same-package tracing through single-return functions (up to five edges). Single-method interfaces require a compatible method signature and a local concrete literal or a literal at the calling site. Caller paths annotate underlying operations without duplicating them.
- First replay showed no new wrapper paths. Inspection of go-jose showed receiver fields. Added field declaration lookup for crypto.Signer and ed25519.PrivateKey with import alias resolution. Parameter shadowing, reassignment, duplicate declarations, pointer mismatch and package boundaries are covered by development fixtures in tests/test_go_callers.py.
- 190 Python tests passed. Worker replays compared identical source inventories in runtime/d23-before and runtime/d23-final. Zero analysis errors and validated SARIF and CBOM exports in all five final runs. Reproduce from the project root with python -X utf8 worker/scan_runner.py ../study44-workspace/scopes/<snapshot> <fresh-output-directory>. Host JWT uses runtime/repository-host-smoke/repository.

| Snapshot | Records before / after | Linked before / after | Known roles among linked before / after |
| --- | --- | --- | --- |
| go-jose__go-jose | 120 / 125 | 29 / 34 | 15 / 20 |
| golang-jwt__jwt | 39 / 39 | 21 / 21 | 8 / 8 |
| host-jwt (repeat checkout) | 39 / 39 | 21 / 21 | 8 / 8 |
| paramiko__paramiko | 23 / 23 | 1 / 1 | 1 / 1 |
| jpadilla__pyjwt | 23 / 23 | 8 / 8 | 8 / 8 |

- New go-jose evidence at asymmetric.go:487 (Ed25519) and cryptosigner/cryptosigner.go lines 105, 117, 139 and 141 (signature role, concrete algorithm unknown). All four generic calls abstain from recommending a target and have no available patch. Role coverage increased from 51.7% to 58.8% for this snapshot. No independent accuracy claim.
- No real snapshot exercised the new forwarding paths. Those paths remain fixture-tested. Restricted to simple local Go types and declarations. Cross-package calls, dynamic factories, embedded interfaces, tagged files and test files remain outside this pass. Next collect independent wrapper cases and review before extending inference. Graphify CLI unavailable.

## D24–D30 · Development batch 1 and private pilot preparation

- D24/D27. Added direct Maven and PEP 621 declarations, Pipfile.lock, Go indirect markers, npm nested/hoisted dependency resolution and unresolved edges. File scope, package leads and declared provider relationships stay distinct from observed operations. Batch 1 scoped source lacks manifests. Separate full checkout replays in runtime/d30-manifests found 14 Auth0 JWS declaration links, plus 276 locked package nodes and 362 requires edges for panva/jose. TypeScript is still unsupported.
- D25/D26. Initial development run found zero observations in Auth0 and JJWT. Reviewed delegated JWS calls and dynamic JCA factories. Added named/destructured Node imports, key loading, generation, JWS and Web Crypto object arguments, JCA/JCE configuration, provider overloads and dynamic algorithm abstention. Auth0 now has 25 observations with zero determinate roles. All 12 JJWT observations and all 1,379 Bouncy Castle observations are configuration. No runtime use is asserted.
- D28. Implemented triage-v1 review scoring and confidentiality lifetime plus migration duration comparison against an operator-defined horizon. Missing evidence stays unknown. Policy is heuristic and has no empirical risk calibration.
- D29. Cache normalized Python, Go, Java and JavaScript observations. Recompute package resolution and plans. Batched writes preserved site, role, operation, status, rule, graph and error outputs on all 11 snapshots relative to runtime/d30-pilot2. Warm replays of Auth0, go-jose, JJWT and PyJWT reused 552 file observations and preserved the same evidence. Owner-restricted, read-only local checkout overlay disables signup and public URLs, hides excerpts and removes temporary snapshots on normal exit. No hosted Git credentials.
- D30. [Batch results](D30_BATCH01.csv) cover 11 exact ledger matches and one analyzer hash. Standalone outputs in runtime/d30-final include JSON, SARIF, CBOM and provenance. Seven complete, four partial due to Rust or TypeScript (ring, rustls, pyca/cryptography and panva/jose). 9,231 supported files processed, 248 leads, 18 candidates, 1,486 linked observations including 1,397 configuration sites. Of 89 other observations, 32 are parsing, six generation and 51 signing/verification/encryption/decryption. 38 of 89 have determinate roles. No TPR or precision claims. Batch 1 remains development only.
- The Bouncy Castle Windows replay exceeded the queued 300-second default. After the replay added a parent-worker timeout option (30–1800 seconds, default unchanged). This changes the engine tree hash for subsequent runs. 197 Python and 22 backend tests passed. Frontend build and private Compose configuration check passed. Graphify executable unavailable.
- [Operator guide and release gates](../../D24-D30-PILOT.md). Added scripts/review_batch.py and scripts/blind_review.py. Pending independent frozen repository sample, source-only human reviews, adjudication, baseline evaluation, live isolated pilot, security review and release decision. Next improve actual Java calls beyond configuration and TypeScript support. No publication or deployment performed.

## D31-D40 | 21 December 2026 | Multilingual discovery and private pilot

[Reproduction guide](../../D31-D40-VERIFICATION.md) and [frozen replay summary](D40_BATCH01.csv).

| Stage | Change and verification |
| --- | --- |
| D31 | Straight-line Java receiver state. Corrected reinitialization after a mismatched call. Lifecycle test passed. |
| D32 | Typed JS and TSX parsers. Two cumulative checks passed including shadowed input. |
| D33 | Rust qualified and aliased calls. Three cumulative checks passed. |
| D34 | JOSE and jsonwebtoken resolution with unknown concrete algorithm. Four checks passed. |
| D35 | Bounded reverse import graph, cycle protection and Cargo evidence. Five checks passed. |
| D36 | Replaced 200-edge preview with search, filtering, paging and focus navigation. Node graph test with 350 relationships and production frontend build passed. |
| D37 | Offline TLS config and public certificate fingerprints. Six cumulative Python checks passed. |
| D38 | Offline CBOM join. Seven checks passed including duplicate-reference rejection. Actual CertPing export still needed. |
| D39 | Exact-start comparison and fixed-seed clustered resampling. Eight checks passed, then nine with the adjudication and timeout regression. No independent accuracy result. |
| D40 | 206 Python tests and 22 Java tests passed. Local Spring Boot H2 plus worker completed two scans with four observations each. Repeat reused three files. Verified cross-account isolation, registration control, remote rejection and JSON/SARIF/CBOM downloads. File-backed restart failed read-only. In-memory pilot passed. Docker unavailable. |

All 11 source ledgers matched. Final directory runtime/d40-final has a single engine identifier. Standalone scans recorded 9,849 inspected files, 248 import leads, 18 candidates and 2,022 linked observations. Nine scopes completed without analysis errors. Rust parsing failed in pyca/cryptography src/rust/cryptography-x509/src/extensions.rs and rustls/rustls rustls/src/server/hs.rs. Keep both failures visible.

Of 2,022 linked sites, 1,399 configured an API, 391 generated keys and 35 parsed material. The remaining 197 were 96 sign, 19 verify, 31 encrypt, 16 decrypt, 23 exchange and 12 hash sites. Among 623 non-configuration sites, 156 had a role answer. Bouncy Castle alone accounted for 517 additional non-configuration sites, including 382 key generations. This is developer replay evidence only. No held-out labels changed.

Open work: independent labels and comparator outputs, vendor CBOM interoperability, Rust grammar limitations, persistent database recovery, live container and external pilot validation. Graphify CLI missing. No release or publication.

## D41 - Role evidence and restart verification

Replayed the same 11 scopes and all 623 non-configuration sites. Role answers rose from 156 (25.04%) to 182 (29.21%). All 26 gains were in Bouncy Castle test sources, with 18 key establishment and eight signature inferences. No other scope gained answers. No site disappeared. Both previous Rust parser failures cleared on this batch.

Separately replayed Vault, Paramiko and seven Ratneshp1122 repositories. No change in role answers (11/220). Two residual file errors were recovered on isolated, hash-checked retests after parser changes. The full-run rows retain those errors. Paramiko appears in both groups. Do not pool them.

209 Python tests passed. The local six-language lab matched 26/26 expected calls with zero hits on four negative controls. File-backed restart and disposable Docker checks passed. Graphify rebuilt the code graph, with a warning for the malformed demo fixture. These are development checks. Independent labels, paired external comparison, vendor exports and an authorized external pilot remain outstanding.

See [D41 verification](../../D41-VERIFICATION.md), [repository ledger](D41_REPLAY.csv) and [individual role changes](D41_ROLE_CHANGES.csv).

## D42 - Vault certificate evidence | 21 December 2026

| Scope | D41 | D42 | D42 coverage |
|---|---:|---:|---:|
| Vault | 6/215 | 110/215 | 51.16% |
| Extension including Vault | 11/220 | 115/220 | 52.27% |
| Original 11 scopes | 182/623 | 182/623 | 29.21% |

Replayed 20 scopes on a single engine with matching source ledgers, no added or removed eligible sites, no lost answers and zero reported analysis errors. The extension includes Paramiko again. Keep the groups separate.

Vault produced 786 records across 4,993 files, including 555 import leads, 16 candidates and 215 linked sites. Of 209 previously unresolved parses, 104 (49.76%) gained inferred certificate_identity labels. These include 86 downstream uses and 18 local issuance round trips. Counting downstream evidence only would give 92/215 (42.79%). The 105 remaining unknowns are 60 certificate or collection parses and 45 key parses. All 209 plans retained manual review with no patch.

83 gains came from _test.go files and 21 from other files, including test helpers. The changes measure certificate handling, not private key purpose or independent accuracy. 241 Python tests passed. The separate six-language lab matched 26/26 expected calls, with no unexpected results or hits on four controls.

Next, trace typed returns and cross-file consumers. Validate with independent blinded labels before making accuracy claims. Keep key purpose separate from certificate handling.

[Verification](../../D42-VERIFICATION.md) | [Replay](D42_REPLAY.csv) | [Role changes](D42_ROLE_CHANGES.csv) | [Vault audit](D42_VAULT_AUDIT.csv)

## D43-D50 | 21 December 2026

| Milestone | Implemented and tested | Checks passed |
|---|---|---:|
| D43 | Trace a parsed private key to a direct Go X.509 signing argument. No existing Vault unknown resolved. | 64 |
| D44 | Typed Java engines and dedicated key families. First run caught stale signature state. Tightened initialization checks and reran. | 14 |
| D45 | Node hash chains, key agreement, Web Crypto digest and literal JWS algorithm roles | 12 |
| D46 | Rust ring and AWS-LC HMAC, chained verification and additional SHA digests | 13 |
| D47 | Rebuild a Java helper index across files from cached summaries. Reject competing helper definitions. Limited to direct typed certificate helpers. | 4 |
| D48 | Bouncy Castle typed lightweight digest, MAC, signer and agreement calls | 13 |
| D49 | Frozen target-line scoring on independently AI-authored examples | 15 |
| D50 | Paired scan guard and complete regression suite | 2 focused, 257 full |

All 20 scopes matched source manifests. No previous linked site was dropped or known role or confidence changed. No reported analysis errors. Twelve parser compatibility recoveries. Paramiko appears twice across groups.

| Cohort | D42 | D50 same sites | D50 all sites |
|---|---:|---:|---:|
| Original 11 scopes | 182/623 | 219/623 (35.15%) | 1645/2049 (80.28%) |
| Extension | 115/220 | 115/220 | 119/224 |
| Vault within extension | 110/215 | 110/215 | 114/219 |

50% on the original cohort remains unmet by 93 answers. All 37 gains came from Bouncy Castle (20 key establishment, 5 signature, 12 certificate identity). 1412 of 1426 new batch sites also come from Bouncy Castle. Treat site concentration and type-only inference as limitations. Vault retains 105 unresolved sites. Do not interpret coverage as correctness.

Frozen 47-case synthetic comparison with 38 positives and 9 negatives. D42 operation precision 18/18 and recall 18/38, strict role precision 13/14 and recall 13/30. D50 operation precision 21/21 and recall 21/38, strict role precision 16/17 and recall 16/30. One unsupported certificate answer in both engines (serial number inspection). Targets include unsupported Java wildcard imports, JS aliases and Rust calls. This is a separate AI-authored study, not independent human labels or real-code precision. D42 reference matched the recorded analyzer hash.

Original synthetic lab 25/26 expected entries matched, all four negative controls clear. js/node.js line 7 now labels literal HS256 as MAC rather than unknown. Original fixture preserved. Review this expectation before release. The lab has 20 operations and six configuration entries. Offline demonstration includes only the operations.

[Run ledger](D50_REPLAY.csv) | [Changed roles](D50_ROLE_CHANGES.csv) | [Added sites](D50_ADDED.csv) | [Unresolved sites](D50_UNKNOWN.csv) | [D42 benchmark](D49_D42_BLIND.json) | [D50 benchmark](D49_BLIND.json) | [Protocol](../../D49-PROTOCOL.md)

## D51-D70 | 22–23 December 2026

### Dashboard and replay

Scan #24 on the review stack used engine ca87936ef50b, 2,664 files, 422 records, four linked answers and one error. Kept its original evidence. The rebuilt dashboard excludes configuration from eligibility, identifies the saved scan and shows engine and source separately from workspace totals. The historical overview includes repeat scans.

[Live Vault #25](http://127.0.0.1:5174/scans/25) completed on engine bea72d73c79d. All 790 finding locations, primitives, detection classes, operations, roles and confidences matched the CLI multiset. Source commit, snapshot and analyzer hashes matched. No errors. 555 import leads, 16 candidates, 219 eligible operations and 114 roles answered (52.05%). Vault's original 215-site cohort remains 110/215. Its 105 unknowns persist.

| Group | D50 | D60 and D70 | Original sites at D70 |
|---|---:|---:|---:|
| First 11 scopes | 1645/2049 | 1650/2053 | 220/623 (35.31%) |
| Nine extension scopes | 119/224 | 120/225 | 115/220 |
| Vault, included in extension | 114/219 | 114/219 | 110/215 |

No dropped eligible sites, known roles or confidence changes on the 20 scopes. Paramiko is present twice. Only one existing site gained a role in the original group. The original-cohort thresholds (50% at D60 and 60% at D70) and Vault threshold (65% at D60) were missed. D70 added inventory work, without changing D60 coverage. Avoid interpreting expanded coverage as accuracy.

### Changes and tests

D51 corrected counts and documented 17 misses and a disputed label. D52–57 added bounded Java wildcard and alias handling, typed Go certificate helpers, Python wrapper edges, JS aliases and Rust typed receivers. D58–60 added a common operation record, dependency edges and frozen comparison gates. D61–64 added eight lexical languages. D65–69 added offline manifest, framework, TLS, cloud metadata and CBOM evidence. D70 exercised syntax and comment variations and replayed new development repositories.

Focused passes after fixes, D51 through D60 respectively: 3, 6, 7, 40, 7, 12, 2, 4, 2, 3. D61 through D70: 1, 2, 2, 2, 10, 1, 10, 4, 2, 514. Full suite 788 passed, including 512 generated lexical variations. Spring 22 passed and frontend production build succeeded. Fixed a missing mock file, JS alias blocking, inventory-only counting and Windows console encoding during validation.

### New scopes and evaluation limits

37 additional public revisions acquired. Of 37 full runs, 24 completed, 10 were partial and three were stopped by the 2 MB single-file limit. The three follow-up scans of bounded source subtrees remain inventory-only. Five acquisition attempts failed (jpadilla/pyjwkest, filippoio/age, rustls/rustls-pemfile, libsodium-net/libsodium-net, davidanson/CertCheck). The extra cohort is for development. It cannot establish the planned independent parsing rate. No new independent human labels.

On the 47 previously seen synthetic cases, operation TP/FP/FN/TN were 33/0/5/9. Strict known-role precision 24/25 and recall 24/30. Three nested Java calls, one JS digest and one Rust finalization were missed on their designated lines. One certificate serial-number inspection remains over-answered under this rubric. The original HS256 expectation remains unchanged. These cases informed development.

[Scope, limits and commands](../../D51-D70-VERIFICATION.md) · [Live comparison](D70_LIVE.json) · [D60 replay](D60_REPLAY.csv) · [D70 replay](D70_REPLAY.csv) · [Extra repositories](D70_EXTRA.csv) · [Subset follow-ups](D70_SUBSETS.json) · [Regression by language](D70_BY_LANGUAGE.json) · [Disagreement ledger](D51_REVIEW.json)

## D70r · 23 December 2026 · Semantic replay before D71

The original 11 repositories now have a role at **314 of 623** fixed operation sites (50.40%). The D70 value was 220 of 623 (35.31%). The difference is 94 answers, or 15.09 percentage points. The denominator is the original D42 set of linked operations, excluding configurations. Every site was retained. Vault is a separate development scope.

| Scope | D70 | D70r | Unanswered |
|---|---:|---:|---:|
| Original cohort | 220/623 | 314/623 | 309 |
| Bouncy Castle within original cohort | 174/517 | 262/517 | 255 |
| Bouncy Castle across all linked operations | 1,587/1,930 | 1,675/1,930 | 255 |
| Expanded 11-repository run | 1,650/2,053 | 1,744/2,053 | 309 |
| Vault across all linked operations | 114/219 | 122/219 | 97 |
| Extension including Vault | 120/225 | 128/225 | 97 |

Rows overlap. The expanded run includes additional previously supported calls, so its 84.95% cannot be substituted for the fixed result. Two scopes use Paramiko in different groups. The scan ledger counts scopes, not unique repositories.

### What changed

- Java now prefers the declaration in the current compilation unit for a local helper. It follows one direct return through a constructor-discriminated overload. All candidate overloads in the selected unit must agree on the consumed parameter. Public-key accessor arguments have a separate slot from whole pairs. Ambiguous remote definitions remain unresolved.
- A new Java consumer pass examines local key-pair declarations, typed JCA and KEM receivers, dedicated OpenPGP tags, wrapping modes and Bouncy Castle builders. It requires the relevant argument position and accessor. Competing consumers, unsupported escapes and reassignments block this pass. This is bounded syntax analysis. It cannot establish all runtime types or downstream intentions.
- Six Node JWS cases have literal algorithms on a local constant header. Four are MACs and two are signatures. Mutation, spread, unsupported algorithms and the unsigned mode do not justify an answer.
- Vault adds five typed X.509 chain insertions, two certificate signature-algorithm inspections and one certificate DER to PEM conversion. These describe certificate handling. No purpose is assigned to a parsed key from its type alone.

### Interpretation and outstanding review

Bouncy Castle accounts for 88 gains (56 certificate identity, 13 signature, 13 key establishment and six key transport). 87 occur under test directories and one in CompositeKEMExample.java. All six JWS gains are tests. **Every original-cohort gain is in test or example code.** These are real repository locations, including repeated patterns across source sets. They do not establish production coverage, independent correctness or migration safety. Three of the eight additional Vault gains occur in Go test files.

The paired audit checked identical source manifests, site sets, known roles and confidence for 54 comparable scopes. It preserved 1,817 previous answers with no change in previous target algorithms. All 102 new answers were inferred. All require manual intervention. The planner returns manual review for 94 and ML-DSA assessment for eight. None has a patch available. Independent review is pending. Use the evidence ledger for adjudication after blinded review, never as an annotator input.

817 automated tests passed, including 29 new positive and negative checks. The 47 exposed regression cases remained at operation TP/FP/FN/TN of 33/0/5/9 and strict role precision 24/25, recall 24/30. One previous certificate-metadata over-answer remains under that rubric. In CryptoLab 25 of 26 expected entries matched. HS256 verification still maps to MAC where the frozen fixture expects unknown. Four negative controls, no missing or extra sites.

The 20 primary runs reported zero scan errors and 12 parser recoveries. Of 37 supplemental attempts, 24 completed, ten had partial coverage and three exceeded the existing 2 MB single-file cap (xxHash, libsodium, swift-crypto). Bounded follow-ups on source subtrees remain inventory-only. The previous five unavailable checkouts were outside the frozen replay. Failed and partial runs remain in the ledger.

Within Bouncy Castle, 230 key generation and 25 cipher operations still lack sufficient evidence. Other original gaps are 27 Go parses, 18 Node JWT operations and nine JOSE operations. Vault retains 97 unanswered sites. The next checks should cover cross-procedure key uses and explicit evidence of the purpose of wrapped or encrypted data. Preserve abstention for opaque inputs and mixed-purpose keys.

[Replay](D70r_REPLAY.csv) · [Audit](D70r_AUDIT.json) · [Review ledger](D70r_REVIEW.csv) · [Unanswered](D70r_UNANSWERED.csv) · [Supplemental attempts](D70r_EXTRA.csv) · [Subtrees](D70r_SUBSETS.json) · [Regression](D70r_REGRESSION.json) · [Reproduction](../../D70r-REPLAY.md)

### Live dashboard verification

The local dashboard served the rebuilt D70r comparison panel. [Vault scan 27](D70r_LIVE_vault.json) matched 790 records and [Bouncy Castle scan 28](D70r_LIVE_bcjava.json) matched 3,310. Both completed with zero missing or additional records and matching source revision, snapshot and analyzer hashes. Earlier jobs remain available. Workspace totals count repeated scans.

## D70s · 23 December 2026 · Production paths and evidence audit before D71

The comparison uses the same D70r inputs and counts each linked operation once. Four newly answered sites come from three Vault files outside the test and example paths. Two sites belong to the same key exchange. No new operations were added to the denominator.

| Scope | D70r | D70s | D70s role coverage |
|---|---:|---:|---:|
| Original 11 repositories, D42 sites | 314/623 | 314/623 | 50.40% |
| Expanded 11 repositories | 1,744/2,053 | 1,744/2,053 | 84.95% |
| Bouncy Castle, all linked | 1,675/1,930 | 1,675/1,930 | 86.79% |
| Bouncy Castle, production candidates | 186/186 | 186/186 | 100.00% |
| Vault, all linked | 122/219 | 126/219 | 57.53% |
| Vault, production candidates | 25/84 | 29/84 | 34.52% |
| Extension including Vault | 128/225 | 132/225 | 58.67% |

The production split is a path heuristic in scripts/export_role_replay.py. It excludes recognized test, example, vendor, fixture, benchmark and similar paths. It does not establish deployment, execution, completeness or recall. Rows overlap. All 255 remaining Bouncy Castle abstentions fall on excluded paths. Vault has 93 unanswered sites including 55 production candidates.

### Source evidence

- In builtin/logical/pki/crl_util.go the parse at line 951 reaches argument three of revokeCert at 956. The typed certificate parameter is read for NotAfter at 1010. This supports certificate handling.
- In builtin/logical/pki/export_crypto.go the parses at 427 and 440 reach typed private and public conversions at 435 and 453. Both are inputs to ECDH at 458. Conversion alone is insufficient.
- In command/server/transit_import_key.go the parse at 208 reaches the typed return at 216. The caller at 136 passes the returned public key to EncryptOAEP at 153. Its plaintext is also the NewKWP key at 142. This last use distinguishes key transport from generic encryption.

The new Go pass handles direct arguments and returns within one file and paired ECDH consumers in a common statement list. It requires observed use. It does not perform whole-program points-to analysis, resolve all external callers or prove runtime dispatch. Each new plan requires manual review and has no patch available.

### D70r evidence verification

The separate, unblinded source checker verified 102 distinct locations against the pinned file hashes. It reads the cited producer and consumer, checks selected helper bodies and tests the effect of removing the cited line in memory. No target source was modified. The checker returned unknown for all 102 removal controls. It found supporting evidence for 100 assignments. Two Vault tests, path_intermediate_test.go line 240 and path_issue_sign_test.go line 142, inspect SignatureAlgorithm. These are metadata observations. Whether that alone should count as certificate identity remains open. The legacy counts include both. Excluding those two answers would yield 124/219 for Vault, with no effect on the original cohort or the production subset. All 102 remain pending independent human review. The checker uses the prior evidence locations, so its agreement is not an estimate of precision or recall.

### Reproducibility and failures

838 tests passed including 21 new Go controls. The paired audit preserved 1,919 prior answers, their confidence and prior target algorithms across 54 comparable scopes. The 20 primary reports contained no errors and 12 parser recoveries. Of the 37 supplemental scans, 24 completed and ten produced partial results. The same three full scans exceeded 2 MB per file (swift-crypto, xxHash and libsodium). Their three bounded follow-ups remain inventory-only.

The 47 previously exposed regression cases retained operation TP/FP/FN/TN of 33/0/5/9 and strict role precision 24/25 and recall 24/30. CryptoLab matched 25/26 with the previous HS256 verification discrepancy. Neither evaluation supplies independent labels for the four new paths.

[Source audit](D70s_EVIDENCE_102.csv) · [New evidence](D70s_REVIEW.csv) · [Path split](D70s_PATH_SPLIT.csv) · [Primary scans](D70s_REPLAY.csv) · [Supplemental scans](D70s_EXTRA.csv) · [Audit](D70s_AUDIT.json) · [Unanswered](D70s_UNANSWERED.csv) · [Reproduction](../../D70s-REPLAY.md)

### Live verification of D70s

The served dashboard contains the D70s engine identifier and production-candidate comparison. [Vault scan 29](D70s_LIVE_vault.json) matched 790 records and [Bouncy Castle scan 30](D70s_LIVE_bcjava.json) matched 3,310. Both had identical pins, snapshot hashes, analyzer hashes, coverage and finding multisets to their respective offline scans. There were no missing or additional findings.

## 24 December 2026 · Roadmap revision after D70s

[Revised D71–D100 timeline](../../D71-D100-ROADMAP.md) combines the Cloudflare JWT inventory approach, BitGo's staged readiness milestones and BNB Chain's component tracker. Cross-package tracing remains in week one. The proposed prototype checkpoint is 28 January 2027 and the evaluation checkpoint is 11 February. D70s stays frozen. This entry records planning only. No implementation status changed.

## 24 December 2026 · Milestone numbering correction

Restored the original [D71–D100 engineering plan](../../D71-D100-ROADMAP.md), including ML, controlled migration and production engineering. The preceding entry’s dates refer to the [P01–P30 industry prototype](../../INDUSTRY-PROTOTYPE-P01-P30.md). D70s remains the last completed engineering checkpoint.

## 24 December 2026 · D71–D75 and P01–P05 research checkpoint

The D70s scanner stays frozen. The new research modules join evidence locally. No prediction is promoted into the dashboard, a migration recommendation or a patch.

| Milestone | Result | Verification and remaining work |
|---|---|---|
| D71 / P01–02 | 2,372 unique records, all CBOM-linked, with stable site and revision keys. Separate synthetic and human files, immutable manifests and a dated capability registry. | Repeat exports matched. 500 human response pairs remain unadjudicated. No verified provider bindings, untouched repository holdout or independent training labels. |
| D72 | Local blinded reviewer portal with two randomized queues of 84 Vault cases and separate adjudication. Includes disagreement history, agreement, kappa and frozen export. | Tested sign-in, role isolation, duplicate rejection, adjudicator gating and freeze on disposable cases. Live decisions remained at zero. Two metadata-only cases remain historical rubric exceptions. |
| D73 | Logistic regression, forest, gradient boosting and linear SVM. | Best classical macro-F1 0.6482 against current rules 0.8103. Four grouped folds on 68 parseable synthetic cases, 4 parse failures. The current rules abstain on two lowercase JWT fixtures in addition to 12 unsupported cases. |
| D74 | Local CodeBERT, GraphCodeBERT and UniXcoder frozen embeddings with fold-specific classifiers. | Macro-F1 of 0.7572, 0.7439 and 0.8704 respectively. UniXcoder gave six false answers on 16 controls versus zero under rules. Keep advisory separation. |
| D75 | Directed call and value-flow features with graph-only and combined baselines. | Macro-F1 0.5900 and 0.6096. GNN deferred until independent labels support evaluation. No product accuracy claim. |
| P03–05 | Vault module and alias index, one-hop typed argument and return tracing, version, configuration and ownership joins. | Replayed 55 unanswered production candidates. One conditional certificate link from cert_verification.go:77 to VerifyHostname at verify.go:789 requires review. 67/84 had declared version context, 84/84 had review routing, 0 confirmed service owners. |

**Verification.** 858 main tests and six isolated portal and ML checks passed. Full replay of all 57 scopes produced 44 matched complete and ten matched partial reports. Three exceeded the single-file limit. 1,923 prior role answers retained their roles and confidence. The 47-case regression retained TP/FP/FN/TN 33/0/5/9 and strict known-role precision 24/25, recall 24/30. The three subset repeats stay inventory-only. CryptoLab remained 25/26 with the existing HS256 disagreement. Original cohort 314/623 and Vault production candidates 29/84 remain unchanged.

[Results and commands](../../D71-D75-RESULTS.md) · [Manifest](D71_MANIFEST.json) · [Replay](D75_REPLAY.csv) · [Vault evidence](P05_VAULT.json) · [Joined summary](D75_JOIN.json) · [Classical](D73_PILOT.json) · [Encoders](D74_PILOT.json) · [Graph](D75_PILOT.json)

Next research gate: complete blinded human review, adjudicate labels and reserve unseen repository families. Preserve synthetic and real-code separation when evaluating hybrid inference. P06–P08 runtime ingestion is outside this checkpoint.


## 2026-12-24 | D76–D100 / P06–P30 • Internal checkpoint

**Decision • Hold.** The implementation adds research and rehearsal paths. No production release, automatic patch, independent accuracy claim or change to the accepted manuscript.

- D76–80 • Grouped synthetic calibration reduced descriptive ECE from 0.3174 to 0.0967. Zero learned hints passed the evidence threshold. The review queue contains 450 items. The original cohort remains 314/623. The exposed deduplicated pool is 1,922/2,372. No new real-code accuracy measurement.
- D79/D99 • Twelve paired inventory comparisons per tool. Semgrep produced eleven complete and one partial report. The ast-grep matcher produced ten complete and two partial reports. CryptoScan produced six complete reports and six nonzero exits (panva/jose, Paramiko, pyca/cryptography, rustls, Vault, Bouncy Castle). No hit counts were substituted on failed runs. The CLI permits nonzero exits for incomplete analysis. Per-file causes were not retained and remain unresolved.
- D81–90 • RSA signature fixture switched to ML-DSA-65 inside a temporary workspace and rolled back. Verified OpenSSL to pqcrypto detached signatures and pqcrypto to OpenSSL ML-KEM-768 agreement. Tamper, wrong-key, ciphertext and incompatible TLS client cases passed. Gate still lacks human approval.
- D91–98 • Report worker handoff, tenant/role checks, aggregate storage and recovery, isolated offline installation, telemetry configuration and fifteen dashboard views. The PostgreSQL 18.7 rehearsal used three workers on 44 complete reports, rejected an expired attempt and checked four restored tables. Incremental worker results matched a complete scan on a flat Python example. Graph traversal matched all 74 inventory families. No live IdP, container rollout or production restore.
- D99–100 • Generated 1,024 synthetic variants. Direct typed calls 64/64, 192 alias abstentions, 768 withheld controls. The opt-in alias experiment matched all fixture expectations and remains outside the scanner and benchmark headline. Broader data collection, independent adjudication, role coverage and security review remain outstanding.
- P06–P30 • Allowlisted synthetic metadata, service evidence, ownership, prerequisites, lifecycle, drift, compatibility, rollback and offline demo. One runtime-only lead remains separate. No production traffic.
- Verification • 1,887 pytest checks including the generated matrix, 15 isolated research checks and 2 database/authentication checks passed. One cache replay failure during concurrent editing passed in isolation and in the full rerun. All 57 frozen attempts replayed once across this combined checkpoint. 44 matched completely, 10 remained partial and 3 hit the size cap. Vite build, packet hashes, local offline HTTP check and Graphify update passed. Docker engine unavailable. No live UI or cluster sign-off.

[Runbook](../../D100-RUNBOOK.md) · [Offline demonstration](P30_OFFLINE.html) · [Replay](D80_REPLAY.csv) · [Provider evidence](D90_LAB.json) · [Status](D100_STATUS.json)


## 2026-12-24 | D100R • Fixed-cohort semantic replay and expanded development scans

**Original 11 repositories • 443/623 (71.11%), previously 314/623.** No previous answers, confidence values or eligible sites lost. The fixed cohort gained 123 Java and six Go roles. Tink contributed seven other answers. All 136 gains came from excluded paths such as tests and examples. This is retrospective coverage. Production improvement and accuracy remain unproven. Vault remains 126/219 overall and 29/84 production candidates.

- Java changes track typed consumers, key aliases, local helpers, certificate subject and signing evidence, and paired cipher round trips. Go changes link X.509 parse sites to JOSE consumers. Automated checks verified the source locations. Independent human adjudication remains pending.
- The main replay covered 57 pinned attempts. 44 complete matches, ten partial and three size blocks. The three separate reduced diagnostics disclose omissions. The expanded pool now has 2,058 answers among 2,372 frozen sites. New public extension results stay separate.
- The public development extension returned 59 complete and four partial reports with seven failed acquisitions retained. Combined distinct repositories with reports 116, complete 102, containing eligible sites 27. None is an unseen evaluation family.
- The grouped synthetic GNN recorded 40/68 correct including rejections, 10/16 false answers on controls and macro-F1 0.583. It is disabled for reported decisions.
- 1,902 pytest checks passed. The independent CryptoLab fixture check matched 25/26 with zero false positives on four controls. The existing HS256 verification annotation expects unknown, while the scanner reports MAC. [RFC 7518 section 3.1](https://www.rfc-editor.org/rfc/rfc7518.html#section-3.1) identifies the algorithm as HMAC using SHA-256. The old expectation and failure remain visible.
- Frontend build, 15-view checksum and data comparison, two 623-row blinded packets and Graphify refresh passed. No live rollout. Historical external tools were not rerun. Independent research numbers remain unset. Release stays on hold.

[Full D71–D100 status and next actions](../../D100R-COMPLETION.md) · [Offline view](D100R_OFFLINE.html) · [Status](D100R_STATUS.json) · [Evidence audit](D100R_AUDIT.csv) · [Extension](D100R_PUBLIC.csv)

## D101–D110 | 54 public repositories | 25 December 2026

- D101. Selected 18 projects in each of three sectors, froze their GitHub revisions and excluded exact repository-name matches in prior manifests. Scanner baseline a5a7724. [Reproduction guide](../../D110-REPRODUCTION.md).
- D102. Source-only archive intake, bounded snapshot, network-disabled Docker worker with read-only inputs. Malformed root and traversal tests passed. After the host session interruption Docker would not start new containers. Retained successful evidence and ran the remainder locally. The final 27 Docker and 27 local reports share one scanner digest. The fallback lacks container isolation.
- D103. [Cryptography](D103_BASELINE.csv) had 12 complete, four partial and two initial acquisition-limit failures. Wycheproof and google-cloud-go were retried on non-generated Go input only. Both retries are partial. The 18 final reports contain 319 answers / 361 linked operations.
- D104. [Banking and payments](D104_BASELINE.csv) had 15 complete and three partial, with 68/71 answered. Plaid's oversized generated client is an exclusion. A high answer fraction on few detected sites cannot establish recall.
- D105. [Certificates](D105_BASELINE.csv) had 17 complete and one partial, with 230/396 answered. All three batches passed pin, count and denominator checks.
- D106. [Combined results](D106_RESULTS.csv) contain 44,410 analyzed files, 2,371 import leads, 174 candidates and 617/828 answered operations (74.52%). 44 complete and 10 partial. 24 reports have zero linked operations. [Issues](D106_ISSUES.csv) include 17 syntax errors and 211 unknowns, comprising 170 parse, 19 generate, 14 encrypt and eight decrypt operations. Runtime and scope are reported per row.
- D107. Recognize Java Ed448 and X448 key generator literals. Six parameterized tests passed including dynamic-name, shadow API and generic-key controls. Preserve unknown when the evidence is ambiguous.
- D108. [Regression replay](D108_REGRESSION.csv) used five matching snapshots across the three sectors. All 286 sites and all 253 previous answers were preserved, with no additional answers. No measured improvement is attributed to the new rule.
- D109. Added a searchable dashboard panel and [offline report](D110_DASHBOARD.html). Checked the embedded data against sector totals and all 54 rows. Docker Desktop remained unavailable for live service verification.
- D110. Evidence consistency gate and normalized [checksums](D110_SHA256.txt) produced. Python suite passed 1,915 tests. Release assessment remains limited to development evidence. No gold accuracy, deployment readiness or automatic changes are claimed.

Next investigate downstream uses of parsed certificates and keys, starting with Boulder, Smallstep and CFSSL. Preserve unknown when no downstream use is established. Obtain independent operation and role labels before reporting precision or recall.

## D111–D150 | 25 December 2026 | Mapper, readiness and controlled patching

[Operator guide](../../D150-OPERATOR.md) · [Dashboard](D150_DASHBOARD.html) · [Evidence](D150_PORTFOLIO.json)

All 54 snapshots matched. 44,410 files, 618/828 role answers (74.64%), 210 unknown, 17 errors. No prior role was lost or changed. The only gain was a test site. The 274 review directions consist of 90 signature, three KEM and 181 PKI directions. There were 554 mapping abstentions. The 1,959-test Python run and frontend build passed. Worker and HTTP smoke checks passed. Independent precision, recall and advice correctness remain unmeasured.

| Day | Focus | Evidence and limitations |
|---|---|---|
| D111 | X.509 field consumers | One new test-site inference in Boulder. No new production answer. |
| D112 | Key lifecycle | First straight-line Go parse-to-call trace with local aliases. No lifecycle reconstruction across arbitrary stores. |
| D113 | Cross-package links | Exact module path and a unique typed first parameter. Candidate only. |
| D114 | Framework wrappers | 27 non-scoring review hints including one possible package link. General dynamic dispatch remains open. |
| D115 | Replay | 54 matching snapshots, 828 original sites, 44 complete and 10 partial. |
| D116 | Mapping catalogue | Versioned role, operation and primitive allowlists plus evidence fingerprints. |
| D117 | Provider registry | Check version, evidence, observation and expiry in supplied records. No live vendor feeds. |
| D118 | Protocol rules | JWT, TLS, PKI, detached signature and KEM prerequisite checks. |
| D119 | Compatibility | Certificate chain, consumers, storage, distribution and rollback blockers. |
| D120 | Mapping tests | Five developer-written cases with ambiguity controls. Independent validation pending. |
| D121 | Asset model | Scope IDs by organization, repository, call position, operation and primitive. Moved lines can change IDs. |
| D122 | Readiness | Capability, identity, transport, research and unclassified layers. Unknown and unobserved remain separate. |
| D123 | Prerequisites | Explicit ownership, same-tenant edges and verifier-before-issuer relationships. |
| D124 | Scheduling | Topological waves, blocked dependants, unresolved controls and cycle handling. |
| D125 | Monitoring | SQLite evidence diff on rerun. No continuous production collector. |
| D126 | Executive report | Aggregate coverage, partial counts and release state. |
| D127 | Engineering actions | 828 records with locations, decision blockers, owner fields and trace IDs. |
| D128 | Controls | Reference crosswalk only. No audit or compliance certification. |
| D129 | CBOM changes | Component-level additions, changes and missing items by bom-ref. Stable identifiers required. |
| D130 | Evidence integrity | Detached lab signature verified. No external trust anchor. |
| D131 | Playbook registry | Two explicit laboratory contracts. No RSA key transport substitution. |
| D132 | AST transformation | Digest-pinned packaged Python selector change only. |
| D133 | Signature integration | ML-DSA-65 sign, verify, changed-message and wrong-key checks. |
| D134 | KEM integration | Standalone ML-KEM-768 agreement. No authenticated protocol integration. |
| D135 | Pull request preparation | Unified diff and local draft metadata. No remote pull request. |
| D136 | Container tests | Non-root read-only network-disabled container with pinned provider wheels. |
| D137 | Cross-provider checks | OpenSSL to pqcrypto signature verification and pqcrypto to OpenSSL decapsulation. |
| D138 | Performance | Two sets of 20 samples, 1.5x median review threshold. No production performance guarantee. |
| D139 | Rollback | Patched and reversed fixture and dependency files in a temporary workspace. Exact bytes restored after isolating Git line endings. |
| D140 | End-to-end rehearsal | Local fixture only. Human approval and production authorization withheld. |
| D141 | Runtime TLS | Existing socket observations with a loopback socket-pair test. No live traffic collector. |
| D142 | Certificate inventory | Joined a local TLS 1.3 peer certificate to its public bundle by fingerprint. Group unmeasured. |
| D143 | Cloud keys | Joined sanitized offline key metadata with service bindings. No live KMS integration. |
| D144 | CI | Read-only GitHub Actions workflow and local regression gates. Hosted CI unverified. |
| D145 | Private source controls | Local bare mirror and immutable commit validation. No hosted private provider onboarding. |
| D146 | Tenant separation | Scoped SQLite job pilot. No production tenant assurance. |
| D147 | Authentication | Revocable expiring service token checks with role and tenant restrictions. No SSO, MFA or enterprise IdP. |
| D148 | Failover | Two SQLite connections tested duplicate submission, expired lease replacement and stale writer rejection. No multi-host trial. |
| D149 | Research gate | Development repositories excluded. No independently adjudicated held-out sample. |
| D150 | Release gate | Evidence checks passed. Commercial beta on hold. |
