# Batch 1 initial observations and first fix

Updated 2026-11-06. Status: initial acquisition/observation completed; iteration remains open for multilingual discovery and broader engine comparison. This is development evidence; accuracy is not scored.

All eleven repositories were acquired at pinned revisions. Source file ledgers, root license file hashes/headers and raw outputs are preserved under review-artifacts/study44/batch01-initial/. License headers were inspected; redistribution of selected snippets still requires file-specific notices and license review, especially mixed-license projects. The current analysis ran only the five Python/Go targets. Six Java/JS/TS/Rust targets are inventoried and explicitly unsupported. CryptoScan remains unrun in this batch.

| Repository | PQMigrate files before/after | PQMigrate records before/after | Semgrep candidates | Semgrep files |
|---|---:|---:|---:|---:|
| jpadilla/pyjwt | 26 / 26 | 19 / 19 | 53 | 26 |
| paramiko/paramiko | 70 / 70 | 22 / 22 | 8 | 70 |
| pyca/cryptography | 243 / 248 | 116 / 119 | 881 | 248 |
| go-jose/go-jose | 73 / 73 | 87 / 87 | 8 | 73 |
| golang-jwt/jwt | 46 / 46 | 14 / 14 | 4 | 46 |

Records include import leads and operation candidates; Semgrep uses a small custom method/API rule set. Counts cannot be treated as TP/FP/FN or compared as equivalent operations. The initial Semgrep JSON contains no engine errors for these five targets. File-count alignment after the dispatch fix is a prerequisite; exact file-set and span matching remain to be verified before scoring.

## Confirmed issue S44-015
The language detector used a 3:1 dominance threshold, suppressing the minority supported language. The cryptography source ledger contains 243 Python and five Go files plus other unsupported languages. The initial PQMigrate run scanned only Python while Semgrep processed Python and Go.

Changed scanner/go_scanner.py to dispatch both language scanners whenever both source types are present. Tests exercise Python-majority and Go-majority inputs, single-language and empty trees, and an actual mixed-source CLI report. Ten targeted dispatch/CLI tests pass with PYTHONUTF8=1. The initial test attempt failed before the code edit due to a Windows text-decoding issue; the successful edit explicitly used UTF-8. CLI subprocess tests also require a UTF-8 process environment for the existing banner.

Replayed all five supported targets with a new preserved source copy under review-artifacts/study44/batch01-dispatch-fix/. Only scanner/go_scanner.py differs from the initial source copy (per-source hash lists retained). Cryptography increased from 243 to 248 scanned files and 116 to 119 records; the other four file and record counts are unchanged. All five reports have empty errors. CLI exit 1 accompanies findings and is expected. No new baseline or gold accuracy result is implied.

## Review queue and pending work
- Engineering candidate queue contains 954 Semgrep matches with same-line PQMigrate overlap flags. Same-line overlap is only a triage aid; each candidate remains unverified. Do not count external-only matches as false negatives.
- Preserve the initial batch outputs and source copies. Review source identity/type evidence before changing semantic rules.
- Add validated external discovery rules for Java, JS/TS and Rust, and obtain a pinned CryptoScan executable. Then rerun this same batch; do not advance to Batch 2 as if multilingual comparison were complete.
- Expand beyond the current narrow Semgrep baseline and implement Go parity for internal baselines.
- Adjudicate original independent labels and independently enumerate complete sampled scopes before real-code precision/recall.
- Verify complete source-file equality and failure handling for all engines. Unsupported language coverage must remain visible.
- No commits or pushes performed. graphify CLI is unavailable; graph update is pending environment repair.
