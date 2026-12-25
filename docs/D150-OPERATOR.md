# D111–D150 | Operator guide
## Start with the evidence

[Dashboard](research/study44/D150_DASHBOARD.html) · [Portfolio](research/study44/D150_PORTFOLIO.json) · [Comparison](research/study44/D150_REPLAY.csv) · [Blockers](research/study44/D150_RELEASE.json)

The prior D110 and original 623-site cohorts are unchanged. Replays use the D101 pinned revisions, D106 scope and archive digests. All 54 final scans used local Docker, with target execution disabled. The first pass ran before Mapper 2.0 was wired in. The second pass is the reported one. Source filters and exclusions remain active, including the two narrower non-generated Go retries. The same 17 recorded analyzer errors remain in aggregate. An empty report cannot establish absence of cryptography.

## Interpret a finding

Operation, role and migration advice have separate denominators. Of 828 operations, 618 have a role. 274 have a specific review direction and 554 abstain from mapping. An identified role can lack a known algorithm or suitable migration rule. The sole new inference came from letsencrypt/boulder, mtcb/mtcb_test.go, line 88. No production improvement is established. Review hints never promote a role.

The ledger contains 90 ML-DSA-65 directions, 3 ML-KEM-768 directions and 181 PKI reviews. These are investigation targets. The public sample contains no verified deployment plan, owners, peer inventory or rollback records. All 828 are blocked. Check scripts/d150_plan.py for an operator configuration path. Its example uses simulated owners. The layer vocabulary is inspired by the [BNB roadmap](https://pqc.bnbchain.org/) and [Web2 tracker](https://pqc.bnbchain.org/web2/). There is no blockchain integration.

## Verify from a checkout named pqc_migration_tool

Use the existing Python 3.12 scanner environment. In PowerShell run

```powershell
$env:PYTHONPATH = (Resolve-Path ..).Path
python scripts/d150_gate.py
python -m pytest -q
```

For the interface, build with npm ci and npm run build in frontend. Use the standalone dashboard if Docker is unavailable. In the existing review stack, deployment/compose.d150.yaml mounts the same nine scanner modules under runtime/d150-live and preserves the previous review database and queue. The study panel is a frozen comparison. New live scan reports carry migration_review at linked non-configuration records. The frontend panel does not recompute the public cohort when a user scans a repository.

## Rerun on fresh storage

Complete the pinned download step in [D110](D110-REPRODUCTION.md). The local worker image pqmigrate-d41-worker:latest must be available. Use a fresh runtime/d150-final workspace for a new engine. The scanner resumes from per-project ok markers. Do not mix cached work from different engine revisions. The aggregation also expects the original D110 local reports in their recorded Docker, native or scoped directories. These contain local evidence excluded from Git. An external checkout can verify the published aggregate and run a new study but cannot reconstruct the old site comparison from aggregate CSV alone.

```powershell
python scripts/d150_scan.py
python scripts/d150_portfolio.py
python scripts/d150_plan.py docs/D150-example.json
python scripts/d150_gate.py
```

The operator example consumes the final report set. It accepts explicit dependencies and verifier_sites plus evidence fields. Provide only pseudonymous identifiers and public certificates. Local observations are advisory. The scheduling demonstration deliberately blocks issuance. The SQLite comparison detects changed evidence on subsequent runs. The cloud metadata adapter accepts offline exports only.

## Laboratory checks

In a disposable Linux environment use Python 3.13, lab100/requirements-wsl.txt and OpenSSL 3.6.2. The container check uses python:3.12-bookworm with Linux wheels for cryptography 51.0.1, pqcrypto 1.0.0, cffi 2.0.0 and pycparser 3.12. Run patcher.controlled.container_cmd(wheel_directory) with subprocess.check_output, parse its JSON and pass it to patcher.controlled.rehearsal in Linux. The rehearsal verifies interoperability and rollback and records time samples. The implementation only transforms the approved detached-signature fixture. The KEM is standalone. Neither operation changes customer source or contacts a repository host. All laboratory results are in [D140](research/study44/D140_LAB.json).

Run python scripts/d150_sign.py with cryptography installed to verify the detached Ed25519 integrity seal. The temporary signing key was discarded. Trust in the accompanying public key requires a separate trusted distribution channel. This classical signature is a local integrity check only. Regenerating evidence changes the signed bytes.

## Release decision

Internal use only. The service identity, job store and metadata adapters are local pilots. Independent annotation, enterprise authentication, production tenant isolation, provider onboarding, recovery exercises, large-scale distributed tests and external security review remain open. See the [logbook](research/study44/LOGBOOK.md) for the milestone boundaries.
