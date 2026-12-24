# Audit and engineering checkpoint 2026-11-02

## Completed
- Preserved pre-edit tracked diff, status and HEAD under review-artifacts/research-2026-11-02. Existing untracked files remain in place; the tracked diff is not a complete source snapshot.
- Validated 500 rows each in annotator-a.csv and annotator-b-reviewed.csv with no schema/provenance errors against the production packet. User confirmed independent completion and B's original filename. This attestation is recorded, not independently verified.
- Excluded byte-identical annotator-b.csv duplicate from pairing. Original provisional A submission is retained; its status vocabulary is not a final-completion status.
- Calculated pre-adjudication agreement: presence 89.0%, kappa 0.780616; operation 84.8%, kappa 0.809337; role 81.2%, kappa 0.757898. These are candidate annotation agreement figures, not scanner accuracy.
- Generated disagreements.csv: 374 field discrepancies across 238 candidates, including free-text context differences. Empty adjudication columns intentionally require human decisions; context text differences need semantic review, not automatic error counting.
- Froze prospective EVALUATION_PROTOCOL_V1.md with SHA256 before new scanner edits.
- Tightened JWT algorithm matching to exact RS256/384/512 and PS256/384/512 identifiers. Added keyword key argument support while retaining RSA identity requirements.
- Targeted regression verification: 24 tests passed. Initial test attempts encountered absent pytest in the bundled runtime and sandbox temp permissions; successful run used existing .venv-d4 and a workspace basetemp.
- Added unscored development discovery runner: import lookup, regex calls, AST methods, full RSA resolver. Ran on six existing fixture files: 24 attempts, all successful. Five behavioral smoke checks passed.

## Source audit findings and limits
Existing changes span CLI, reporting, Python/Go scanning, role inference and dashboard plus many untracked milestone files. Do not overwrite or commit them indiscriminately. Existing RSA-PSS support was already present; this turn narrowed overly broad prefix matching and added keyword calls. Random-byte provenance still does not prove key transport. Legacy run_baselines.py still labels output masks as ablations and couples presence to known roles; preserve historical evidence, use a versioned replacement before new research scoring. This was a focused audit, not a full review of every dirty file.

## Baseline setup and remaining gates
Semgrep rules in experiments/semgrep-discovery.yml are custom development rules, not a representative score for all Semgrep. Rule syntax sources: https://docs.semgrep.dev/writing-rules/rule-syntax and https://docs.semgrep.dev/cli-reference . Semgrep is not installed; no external results are claimed. Next: pin an available engine release, validate/test rules, record rules hash and engine version, retain raw JSON/SARIF and errors, and enforce the protocol's outer 180-second repository timeout. The current local runner is a smoke-test/development exporter, not this complete bounded harness. It supports Python only and has no accuracy scoring. Normalize regex dot locations to AST call spans before matching gold. Select identical files for every engine and avoid following symlink directories in production acquisition.

Proposed external command after version pinning and rule validation:

    semgrep scan --config experiments/semgrep-discovery.yml --metrics=off --disable-version-check --json TARGET

No remote auto rules, upload or target execution is needed. Preserve stdout/stderr, exit status and timeout externally. Go, ECC and broader primitive semantic coverage remain pending.

## Reproduce local checks (PowerShell from D:\workspace)

    $env:PYTHONPATH = 'D:\workspace'
    & '.\pqmigrate-push-stage\.venv-d4\Scripts\python.exe' -m pytest pqmigrate-push-stage/tests/test_python_typed_parameters.py pqmigrate-push-stage/tests/test_callsite_observations.py -q -p no:cacheprovider --basetemp 'D:\workspace\tmp\research-fresh-run'
    & '.\pqmigrate-push-stage\.venv-d4\Scripts\python.exe' -m pqc_migration_tool.experiments.run_discovery_baselines pqmigrate-push-stage/tests/fixtures NEW_OUTPUT.json

Runner refuses to overwrite NEW_OUTPUT.json. Do not publish these fixture counts as independent real-code accuracy.

## Next
1. Adjudicate disputed labels and review all agreements for scope consistency; do not infer independent gold from schema checks.
2. Select fresh held-out repositories, enumerate eligible operation units and freeze manifests before tuning.
3. Expand regression coverage with paired positive/negative identity cases; repair confirmed development misses.
4. Complete pinned external engine execution and common normalized scoring harness.
5. Build separately labeled advice evaluation and bounded PQC interoperability experiments.

No commits or pushes performed. graphify update was attempted but the command is unavailable in this environment.
