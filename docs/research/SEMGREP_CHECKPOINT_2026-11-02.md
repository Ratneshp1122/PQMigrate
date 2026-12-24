# Semgrep baseline setup checkpoint

2026-11-02. Completed a development fixture run, not a real-code accuracy evaluation.

## Result
Pinned Semgrep Community Edition 1.183.0, WSL Python 3.13.12, installed in tmp/semgrep-linux-1.183.0. Dependency versions: review-artifacts/research-2026-11-02/semgrep-environment.txt.

Final evidence: review-artifacts/research-2026-11-02/semgrep-run4/manifest.json and accompanying stdout/stderr. Two rules validated. Both Python/Go fixture files scanned. Five expected matches, no missing/unexpected matches, no negative-control matches, no engine errors. One expected Python match is deliberately an unrelated receiver: this demonstrates the method-name baseline's false-positive limitation, not five verified crypto operations.

Three runner tests pass for nonzero exit/output capture, timeout and missing executable. This runner checks fixture assertions and is not yet the repository-wide scoring harness.

## Failed attempts preserved
Runs 1-3 are not evaluation results. Semgrep's built-in test command raised IndexError during rule/target pairing; default ignores also excluded fixtures. Run 1's fixture names changed during troubleshooting, so its manifest must not be treated as an immutable-corpus run. Run 3 started before a pending file update completed and still used the earlier runner. Run 4 used the final runner with explicit project root and a fixture-local empty ignore policy. Expected locations were checked independently against raw scan JSON instead of the failing native test command. Zero scanned files now fail the success gate.

## Reproduce in WSL
From /mnt/d/workspace/pqmigrate-push-stage:

    '../tmp/semgrep-linux-1.183.0/bin/python' experiments/run_semgrep_evidence.py --engine 'semgrep' --rules tests/fixtures/semgrep_discovery/semgrep-discovery.yml --target tests/fixtures/semgrep_discovery --output review-artifacts/research-2026-11-02/semgrep-NEW

Output must be new; evidence is never overwritten. The fixture rules copy matches experiments/semgrep-discovery.yml. Metrics and version checks are disabled; target code is not executed. Rule validation may fetch Semgrep's public rule-lint configuration; no source upload is required. Each validation/scan command has a 180-second subprocess timeout; production process-tree termination still needs hardening.

## Remaining work
- Extend rules beyond simple method names with identity/context-aware alternatives and meaningful paired negatives before a fair semantic comparison. Do not describe this small rule set as all of Semgrep.
- Normalize locations and complete common-corpus scoring with uniform file policies, failure accounting and source snapshots.
- Adjudicate original A/B labels using ADJUDICATION_INSTRUCTIONS.md; preserve original agreement results.
- Freeze new held-out repository families before tuning. Existing repositories are development only.
- Planner correctness, broader primitives and validated PQC transformations remain separate pending gates.

Official references: https://semgrep.dev/products/community-edition/ ; https://pypi.org/project/semgrep/1.183.0/ ; https://docs.semgrep.dev/cli-reference ; https://docs.semgrep.dev/writing-rules/rule-syntax .
