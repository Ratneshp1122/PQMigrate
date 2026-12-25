# D102–D110 | Reproducing the public source study

## Evidence and scope

The [standalone dashboard](research/study44/D110_DASHBOARD.html) reads embedded aggregates offline. The authenticated dashboard uses the same frozen data. None of these cases was added to the original 623-operation cohort. The scanner did not execute, build or install any downloaded application. No external services were tested.

The [queue](research/study44/D101_CANDIDATES.csv) records the selection at D101. Its unscanned field is historical. [Current status](research/study44/D106_RESULTS.csv) records each pinned revision, archive digest, scanner tree digest, snapshot digest, worker, exclusions, errors, initial outcome and final scope. Metadata for six projects needed inspection. License text was located in CIRCL, AWS LC RS, sigstore-python, rust-jwt-simple and rcgen. RustCrypto elliptic-curves uses package-specific metadata, including the p256 manifest. No source archives are distributed here.

The first attempt is the first completed scanner execution on the selected runtime. A host interruption or a container stuck before startup is an infrastructure incident. The Docker interruption affected the ledger run and the certificate queue. Local reruns used the same engine files, separate output directories and an isolated Python interpreter with a reduced environment. Those runs do not have Docker's network and filesystem isolation. Results from both environments are development evidence. Runtime comparisons would require rerunning on uniform hardware.

## Measurements

- Count unique linked non-configuration operations by file, line, column, primitive and operation. Configuration, import leads and candidates remain separate. No answer means the role is unknown. Coverage is answered operations divided by operations. A zero denominator is undefined.
- A complete run means no recorded analyzer errors, skips or size exclusions in the configured scope. File count is the worker's progress count. Unrecognized extensions and ignored directories fall outside this measure. Empty results cannot establish absence of cryptography. Unsupported languages and third-party wrappers still limit discovery.
- The [issue register](research/study44/D106_ISSUES.csv) groups analyzer errors and unresolved operation types. The 100 MB or 10,000-file acquisition limit stopped two initial attempts. The Go-only retry excludes files over 2 MB, non-Go files and files with generated-file markers. Wycheproof contains test vectors. Its Go harness is not equivalent to analyzing the vectors. Retain the original failures in D103_BASELINE.csv.
- D107 adds bounded JCA Ed448 and X448 generation roles. A generation role describes intended algorithm capability. It does not prove a later use. Generic RSA and EC receive no role from algorithm name alone. The [five-project replay](research/study44/D108_REGRESSION.csv) is a regression check. Baseline figures are frozen. No independent labels were collected. Precision, recall and false advice rates remain unmeasured.

## Verify published evidence

Use Python 3.12 with the project dependencies, Git, curl and a checkout named pqc_migration_tool. From the checkout, include its parent in PYTHONPATH. In PowerShell run

```powershell
$env:PYTHONPATH = (Resolve-Path ..).Path
python -m pytest -q tests/test_d110.py
python scripts/d110_verify.py
git diff --exit-code -- docs/research/study44/D110_SHA256.txt
```

Checksums use LF normalization. The verifier checks internal consistency. Independent reproduction requires the source runs below.

## Rerun in a fresh workspace

Keep the published CSV files before rerunning. Use a fresh runtime directory for every engine revision. The historical baseline used a Windows checkout and the local Docker image pqmigrate-d41-worker:latest. Build an equivalent worker with docker build -f worker/Dockerfile -t pqmigrate-d41-worker:latest . from the repository root if needed and record its immutable image ID. The historical tag alone cannot prove environment identity. The results record actual engine hashes. Git line endings and dependency versions can affect reproduction.

```powershell
git worktree add --detach ../baseline-d101 a5a7724
python scripts/d110.py prepare ../baseline-d101
python scripts/d110.py fetch
python scripts/d110.py scan baseline cryptography
python scripts/d110.py scan scoped C2SP/wycheproof googleapis/google-cloud-go
python scripts/d110_results.py 103
python scripts/d110.py scan baseline banking-payments
python scripts/d110_results.py 104
python scripts/d110.py scan baseline certificates
python scripts/d110_results.py 105
python scripts/d110_audit.py audit
python scripts/d110_native.py google/conscrypt TrueLayer/truelayer-java Adyen/adyen-java-api-library RustCrypto/RSA FiloSottile/mkcert
python scripts/d110_audit.py replay
python scripts/d110_audit.py publish
python scripts/d110_verify.py
python -m pytest -q
```

Use the scoped retry only on initial snapshot-limit failures. If Docker cannot start, python scripts/d110_native.py without repository arguments processes outstanding archives with the frozen local worker. Regenerate the affected sector CSV before aggregation. Only use the local fallback for trusted public source archives in a controlled workspace. Avoid sharing the runtime directory. Archive downloads are pinned by commit. Compare archive and snapshot digests before comparing answers. Hosted tar archives may be regenerated upstream.

For the frontend, run npm ci and npm run build in frontend. The dashboard's repository list is refreshed when the evidence is republished and the frontend rebuilt. Live application scans use the separately deployed worker.
