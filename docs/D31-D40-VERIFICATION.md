# PQMigrate D31–D40 | Verification and operating notes

Development replay and local pilot. All findings describe static evidence. A source site is not proof of deployment or a vulnerability. No customer material was used for the pilot.

## What changed

| Day | Change | Verification and boundary |
|---|---|---|
| D31 | Java object lifecycle | Local factory → initialization → final call. Tests exercise signing, reinitialization for verification, reassignment, encryption and branch boundaries. No interprocedural Java points-to analysis. |
| D32 | TypeScript and TSX | Tree-sitter grammars, imported aliases, Web Crypto object arguments and blocked names. No compiler-level type resolution. |
| D33 | Rust | Selected ring, AWS-LC, sha2, RSA and Ed25519 operations. Tested direct, grouped and aliased imports. No macro expansion or general trait resolution. |
| D34 | Framework calls | Recognize selected jose and jsonwebtoken calls. Unknown underlying algorithm or MAC versus signature distinction stays unresolved. |
| D35 | Transitive module evidence | Python imports and relative ES module imports/re-exports with an eight-hop limit, alternative filename ambiguity checks and cycle prevention. Cargo manifests and lock entries add package evidence. Imports are possible dependencies, not runtime call proofs. |
| D36 | Dashboard graph | Browse incoming and outgoing edges, change focus, go back, search and paginate. Automated render and filtering test uses 350 links. Browser interaction has not been independently tested. |
| D37 | TLS configuration | Nginx-style one-line ssl_protocols and relative ssl_certificate references to public PEM .crt files. Fingerprint of the first certificate only. No live host tests, certificate trust validation or TLS negotiation claims. |
| D38 | Offline CertPing-compatible import | CycloneDX 1.6/1.7 crypto components and dependency references. Exact SHA-256 joins only. Tested with a representative fixture. Real vendor export compatibility still needs verification. |
| D39 | Independent evaluation tooling | Tested exact-start matching, distinct detection and role metrics, unanswered cases, timeout penalties, adjudication checks and repository resampling. Independent results are pending. |
| D40 | Local private pilot | Packaged Spring Boot, disposable H2, two accounts, independent Python worker and two queued scans. No Docker deployment, external systems or persistent recovery validation. |

## Reproduce

From the project root use Python 3.12 and install requirements.txt in the project environment. Use JDK 21 and Maven for the packaged API. The examples use Windows PowerShell.

```powershell
$env:PYTHONUTF8='1'
$py='.\.venv-live\Scripts\python.exe'
& $py -m pytest -q -p no:cacheprovider tests/test_d31_d40.py
& $py -m pytest -q -p no:cacheprovider
Push-Location frontend
node.exe test-graph.mjs
npm.cmd run build
Pop-Location
mvn.cmd -f backend/pom.xml package
& $py scripts/private_pilot.py
```

The pilot runs on an ephemeral loopback port. It generates new account credentials and server secrets for each run, reads the packaged Spring Security library to provision the accounts and removes its temporary directory. Do not point the pilot at a customer database. Private checkout roots default to /sources/private. PRIVATE_CHECKOUT_ROOT allows the operator to select an isolated local mount. Only trusted operators may set this value.

For a local offline configuration review, use a new output path. Use a sanitized source copy containing only approved files. Scans include .conf files, which may contain credentials. Standard mode retains a source snapshot. Private mode removes temporary snapshots after normal completion. Limit filesystem access to outputs.

```powershell
$env:PRIVATE_ONLY='true'
$env:PQMIGRATE_CBOM_FILE='C:\approved\certping-export.json'
& $py worker/scan_runner.py C:\approved\source runtime/tls-example
Remove-Item Env:PQMIGRATE_CBOM_FILE
Remove-Item Env:PRIVATE_ONLY
```

For the queue use an owner-restricted target with cbomFile set to an operator-provided read-only JSON path accessible to the worker. The upper bound is 8 MB. The importer projects cryptographic assets with unique bom-ref values. It accepts SHA-256 hash entries and selected CertPing fingerprint properties. Inspect external_inventory in report.json and configured_certificate, exported_certificate and exported_dependency edges. A common fingerprint identifies the same certificate in both records. It does not prove which application handles TLS. Missing fingerprints stay unmatched. The importer is a bounded projection, not a full CycloneDX schema validator or an authenticated CertPing connector.

## Batch evidence

The [per-repository CSV](research/study44/D40_BATCH01.csv) records file ledger status, engine identity and report hashes. The local results are in runtime/d40-final. The Bouncy Castle report was retained byte-for-byte from runtime/d40-batch and the other ten scopes replayed after the worker mount configuration changed. For a clean rerun use a new common root and one subdirectory per repository.

```powershell
Get-ChildItem ../study44-workspace/scopes -Directory | ForEach-Object {
  & $py worker/scan_runner.py $_.FullName ("runtime/replay40/"+$_.Name)
  if ($LASTEXITCODE -ne 0) { throw "Replay failed for $($_.Name)" }
}
& $py scripts/review_batch.py runtime/replay40
```

## Independent study

Use [the preparation instructions](D24-D30-PILOT.md) and [the evaluation protocol](research/study44/HELD_OUT_EVALUATION.md). Exclude all reviewed development repositories, their forks and closely related families. Do not send the scan outputs with a reviewer packet.

1. Freeze manifests, file hashes, eligibility, the comparison tools and their limits. Collect two independent sheets. Verify actual independence separately.
2. Generate disagreements.csv. Record final_operation, final_role and reason for every disagreement. A rejected call uses none and an empty role. Save the complete agreed and adjudicated set as gold.csv in the same format as the review sheets.
3. Normalize each tool to that same schema plus a status column. Use one row per unique call start. For reviewed files with no predictions use operation none, blank line, column and role, and an evidence note. Status values are ok, timeout, unsupported, parse_error or error. Failures must carry no predictions.
4. Run the command below with separate filenames per tool. Detection matches repository, commit, path, file hash, line and byte column. Operation mismatches are counted separately. Use a fresh freeze if a previously agreed label changes. All gold positives remain in recall, including failed files. No interval is emitted below ten repositories or when fewer than 1,900 of 2,000 replicates yield a defined metric. Seed 314159.

```powershell
& $py scripts/score_review.py runtime/independent runtime/pqmigrate.csv runtime/baseline.csv
```

Remaining release work includes independent human review, actual vendor data, browser acceptance, durable storage restart, Docker stack integration, operational load tests, security review and authorization for a customer pilot. The earlier file-backed H2 test reopened read-only on restart. The passing in-memory exercise cannot clear that issue.
