# D70r replay and dashboard verification

Use the project root and the retained Windows development inputs. The run needs the D41 snapshots, D42 and D70 reports, D70 supplemental checkouts and metadata, the sibling Paramiko checkout, PQMigrate-Blind and PQMigrate-CryptoLab. The local worker reads source files without running the target applications. Keep the review account, runtime artifacts and compose environment private.

The recorded analyzer tree is `a686ad3429ab266e694376103cf3df50b3d039728bb30eb6e2a6a07460a2b17d`. The local frozen copy is in `runtime/d70r-engine`. Use a separate workspace for a fresh run. The replay intentionally refuses to overwrite a frozen engine. Existing results can be audited from the gate step onward without regenerating scans.

```powershell
$env:PYTHONUTF8 = "1"
$py = ".\.venv-live\Scripts\python.exe"
& $py -m pytest -q -p no:cacheprovider
& $py scripts/replay_phase.py 70r
& $py scripts/d70_extra.py --70r
& $py scripts/verify_d70.py --70r
$env:PRIVATE_ONLY = "true"
$env:PQMIGRATE_CBOM_FILE = (Resolve-Path "../PQMigrate-CryptoLab/inventory.json").Path
& $py runtime/d70r-engine/worker/scan_runner.py ../PQMigrate-CryptoLab runtime/d70r-lab
& $py ../PQMigrate-CryptoLab/check.py runtime/d70r-lab/report.json
Remove-Item Env:PQMIGRATE_CBOM_FILE
```

## Validate existing runs and build the dashboard

The gate checks D70 against the new reports and checks D42 site retention separately. The audit includes every supplemental run with comparable reports and lists unsuccessful attempts. The dashboard uses the resulting aggregate table, stored in frontend/src/roleReplay.json. This benchmark is fixed at build time. Live workspace totals change with each job.

```powershell
$py = ".\.venv-live\Scripts\python.exe"
& $py scripts/gate_d70.py 70r
& $py scripts/audit_d70r.py
& $py scripts/export_role_replay.py
Push-Location frontend
npm.cmd run build
Pop-Location
```

## Verify the local review environment

The local overlay requires the existing review deployment, API jar, worker image and D70 target catalog. Check that no jobs are active before reloading services. Wait for Spring Boot startup before submission. The submit command reuses per-target scan markers to avoid duplicates. The compare command only reads existing jobs. It compares the pinned revision, snapshot, engine, linked counts and full multiset of locations, primitives, operations, detection types, roles and confidence levels. It does not certify the accuracy of migration advice.

```powershell
& $py scripts/live_d70r.py prepare
docker compose --env-file runtime/compose-review.env -p pqmigrate-review -f deployment/compose.yaml -f deployment/compose.d70r.yaml up -d --no-build --no-deps api worker frontend
& $py scripts/live_d70r.py submit
& $py scripts/live_d70r.py compare
```

Open [the local workspace](http://127.0.0.1:5174/). Select the D70r pinned targets when comparing with this benchmark. An older job or a scan of a changing default branch can legitimately have different counts.
