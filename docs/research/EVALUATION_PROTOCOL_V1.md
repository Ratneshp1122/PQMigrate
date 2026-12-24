# Evaluation protocol v1
Frozen before this turn's scanner edits, 2026-11-02. This is a prospective definition freeze, not a claim of preregistration or untouched historical data.

## Corpora and leakage
The 72-case synthetic pilot remains historical. New synthetic fixtures are development regression evidence. Existing exposed GitHub repositories and their forks remain development only. Select and revision-pin unseen repository families before inference or tuning. Record license, source hash, file/function scope, language, acquisition failures and exclusions. No fixed success-count target.

## Unit and matching
For new real-code detection, one eligible call site is an operation unit identified by repository commit, relative path and AST start/end location. Enumerate all eligible calls in sampled complete functions/files, including misses. Imports and algorithm strings are inventory leads, not call operations. Match predictions one-to-one by call location; retain and report duplicate predictions separately. Multiple crypto operations on one line require columns/spans; unresolved locations require review rather than automatic matching. Candidate-selected packets support only candidate-conditioned results, not repository-wide recall.

## Gold and independence
Two blinded reviewers independently label presence, primitive, operation, semantic role, protocol and uncertainty with evidence spans. Obtain independence attestations; preserve original packets and hashes. Compute field-wise agreement and kappa before adjudication; undefined statistics remain null. Preserve disagreements and adjudication reasons. Uncertain gold cases remain counted and reported separately; do not force labels or silently drop them. Lock labels before scoring. No tool output or generated fixture expectation substitutes for independent real-code gold.

## Accounting
Presence detection is independent of whether a role is answered. On resolved gold units, report TP/FP/FN, precision TP/(TP+FP), recall TP/(TP+FN). Role coverage is answered gold-positive units / all gold-positive units; conditional correctness is correct roles / answered gold-positive units; role end-to-end correctness is correct roles / all gold-positive units. Report roles predicted on negative controls separately. Undefined ratios are null. Failures and unsupported inputs stay in attempt counts; gold-positive units on failed inputs count as misses in end-to-end detection. Also report successful-input-only scores, explicitly labeled. Parser failures, timeouts and crashes have separate rates and logs.

## Advice
Advice has independent gold labels: acceptable alternatives, mandatory prerequisites, prohibited recommendations and justified abstention. Report recommendation accuracy, coverage, abstention, blocker correctness and unsafe recommendation counts both per issued recommendation and per eligible case. Unknown gold advice is not automatically safe. Role non-answer is not planner abstention. Separate gold-role planner tests from end-to-end inferred-role tests.

## Baselines
Compare primitive/import lookup, regex-call matching, AST method matching and full resolver on identical cases. Add pinned Semgrep engine and rules plus CryptoScan inventory comparison. Archive exact commands, versions, rules SHA256, input hashes, stdout/stderr and raw predictions. Inventory-only outputs receive inventory scores, not fabricated role predictions. Keep the old pilot accounting unchanged; use a new schema for the new evaluation. Post-prediction masks are sensitivity checks, not component ablations.

## Resource limits and statistics
For the proposed common real-code harness use 180 seconds wall time per engine/repository invocation, one engine at a time, identical source-selection policy, recorded hardware and environment. Any later change needs a protocol revision before test execution. Record engine startup separately where feasible. Use paired repository-cluster bootstrap intervals (10000 replicates, seed 20261102), disclose few-cluster limitations, category breakdowns and undefined denominators. No natural-code confidence claims from synthetic fixture results. Do not select the best seed or split after observing outcomes.

## Release gate
Preserve source identity including dirty changes, corpus lock, labels, predictions, scoring code and complete logs. Reproduce from a clean checkout before paper claims. Expert feedback may trigger a versioned protocol amendment, never silent relabeling after test results.
