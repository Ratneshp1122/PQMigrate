# Reproduce the D70s production comparison

Use a separate run workspace with the D70r inputs and retained results described in [the previous replay guide](D70r-REPLAY.md). Keep the D41 checkouts, D42 fixed-site reports, D70r baseline reports and supplemental pins unchanged. Preserve the local runtime directory and review credentials privately. The recorded engine digest is `27b5f45cc161644f9d4c650971426431a0fe8c77d36efdb72a255f8029c7536d`.

## Fresh replay

Use the root of pqmigrate-push-stage. The first replay command deliberately refuses to overwrite an existing frozen D70s engine. For an existing run skip to the verification commands.

```powershell
$env:PYTHONUTF8 = "1"
$py = ".\.venv-live\Scripts\python.exe"
& $py -m pytest -q -p no:cacheprovider
& $py scripts/replay_phase.py 70s
& $py scripts/verify_d70.py --70s
& $py scripts/d70_extra.py --70s
$env:PRIVATE_ONLY = "true"
$env:PQMIGRATE_CBOM_FILE = (Resolve-Path "../PQMigrate-CryptoLab/inventory.json").Path
& $py runtime/d70s-engine/worker/scan_runner.py ../PQMigrate-CryptoLab runtime/d70s-lab
& $py ../PQMigrate-CryptoLab/check.py runtime/d70s-lab/report.json
Remove-Item Env:PQMIGRATE_CBOM_FILE
```

## Check retained evidence

The prior evidence script is an unblinded source consistency check. It checks cited locations and targeted helper patterns. It does not use the scanner to produce the comparison labels. The path split is an approximation for prioritization. Inspect the CSV rows before interpreting changes.

```powershell
$py = ".\.venv-live\Scripts\python.exe"
& $py scripts/verify_prior_evidence.py
& $py scripts/gate_d70.py 70s
& $py scripts/audit_d70r.py --70s
& $py scripts/export_role_replay.py
Push-Location frontend
npm.cmd run build
Pop-Location
```

## Local dashboard

The D70s overlay retains previous targets. To compare existing scans run only the last command. To launch the local environment, ensure there are no active jobs and use the existing local review account, built API jar and worker image. Wait for the API to start before submitting. The submit command preserves existing run markers. The comparison reads the complete finding multisets as well as source revision, snapshot, engine and coverage.

```powershell
& $py scripts/live_d70r.py prepare --70s
docker compose --env-file runtime/compose-review.env -p pqmigrate-review -f deployment/compose.yaml -f deployment/compose.d70s.yaml up -d --no-build --no-deps api worker frontend
& $py scripts/live_d70r.py submit --70s
& $py scripts/live_d70r.py compare --70s
```
