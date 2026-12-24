# D41 verification

## D41 - Role evidence and restart verification

Replayed the same 11 scopes and all 623 non-configuration sites. Role answers rose from 156 (25.04%) to 182 (29.21%). All 26 gains were in Bouncy Castle test sources, with 18 key establishment and eight signature inferences. No other scope gained answers. No site disappeared. Both previous Rust parser failures cleared on this batch.

Separately replayed Vault, Paramiko and seven Ratneshp1122 repositories. No change in role answers (11/220). Two residual file errors were recovered on isolated, hash-checked retests after parser changes. The full-run rows retain those errors. Paramiko appears in both groups. Do not pool them.

209 Python tests passed. The local six-language lab matched 26/26 expected calls with zero hits on four negative controls. File-backed restart and disposable Docker checks passed. Graphify rebuilt the code graph, with a warning for the malformed demo fixture. These are development checks. Independent labels, paired external comparison, vendor exports and an authorized external pilot remain outstanding.


## What changed

For a generated Java key pair, the resolver follows the local value into a matching signing, verification or key agreement API. It requires an identifiable consumer and leaves ambiguous, reassigned or conflicting uses unresolved. A role inferred from a consumer remains marked inferred. For example, the EC generator in CompositeKeyTest.java at line 188 now has evidence from initSign at line 202.

The Rust grammar was upgraded to 0.24.2. Bounded compatibility handling preserves source offsets for supported Rust predicates, JSX text and parenthesized JavaScript decorators. A failed reparse remains visible. SQLite cache connections close explicitly so Windows can release temporary files.

## Reading the runs

Coverage counts role answers among linked sites excluding configuration. Import leads and unlinked candidates stay outside that denominator. The 11 scopes produced 2,288 records across 9,849 inspected files, including 1,399 configuration sites. There are 441 unanswered sites. Coverage cannot measure missed operations, precision or accuracy.

| Additional scope | Files | Records | Answers / eligible sites |
|---|---:|---:|---:|
| HashiCorp Vault | 4,993 | 786 | 6 / 215 |
| Paramiko | 70 | 23 | 1 / 1 |
| PQMigrate | 132 | 51 | 4 / 4 |
| BWF-Web-Dashboard | 228 | 0 | N/A |
| PayFlow | 23 | 2 | N/A |
| aml-forensic-platform | 22 | 1 | N/A |
| AI-Agent-Middleware | 5 | 1 | N/A |
| QuantumWarden | 2 | 0 | N/A |
| SignalForge | 15 | 1 | N/A |

N/A means no eligible linked site. Zero findings cannot establish absence of cryptography. Vault has 209 unanswered sites. Trace parsed material into consumers before assigning purpose. Prioritize real application code and review a separate sample of unflagged files.

The full extension went from eight file errors to two. Follow-up parsing of both remaining files yielded no findings or errors. See [retest hashes](research/study44/D41_RETEST.json). The [run ledger](research/study44/D41_REPLAY.csv) preserves the original engine and snapshot hashes. The [changes](research/study44/D41_ROLE_CHANGES.csv) preserve each inference. Re-run the full suite of scans with a single final engine before publishing.

## Local reproduction

From pqmigrate-push-stage in PowerShell, with the existing virtual environment and sibling PQMigrate-CryptoLab checkout at 8c343f3, use a new output directory for the lab. The comparison reads saved before/after directories under runtime and regenerates the CSVs.

```powershell
$py = '.\.venv-live\Scripts\python.exe'
& $py -X utf8 -m pytest -q -p no:cacheprovider
& $py -X utf8 scripts/compare_d41.py
$env:PQMIGRATE_CBOM_FILE = (Resolve-Path '../PQMigrate-CryptoLab/inventory.json').Path
& $py -X utf8 worker/scan_runner.py ../PQMigrate-CryptoLab runtime/lab-repeat
& $py ../PQMigrate-CryptoLab/check.py runtime/lab-repeat/report.json
Remove-Item Env:PQMIGRATE_CBOM_FILE
```

The lab exercises Python, Go, Java, JavaScript, TypeScript and Rust with a synthetic certificate inventory. Its controls cover a bounded set of examples. The Docker pilot checked registration closure, account isolation, web access, evidence retention, exports and repeat scanning (31 records each time). The host pilot verified file-backed recovery outside the restricted sandbox. See runtime/d41-host.log and runtime/d41-containers.log. No customer data or production deployment was required.
