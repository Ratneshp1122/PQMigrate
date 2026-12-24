# Repository-separated evaluation protocol

Status as of 16 November 2026. The 44-repository manifest assigns repositories to development. The final holdout manifest and independent adjudicated labels are pending. This protocol establishes measurement rules for a separate evaluation.

## Corpus freeze

1. Select unseen repository families for the supported-language evaluation. Group forks, mirrors, vendor copies and closely related projects. Check duplicate source and function bodies across groups before locking the test set. Compare against the Study44 and previous annotation corpus provenance.
2. Pin commits, enumerate eligible files and retain file hashes and exclusions. Choose complete file samples before reviewing findings. Include independently enumerated operations in unflagged files, negative controls and genuinely unresolved contexts. Keep tool-union candidates as an additional diagnostic stratum with its own denominators.
3. Two independent reviewers enumerate and label source with predictions hidden. Use repository, file, call span and operation as the unit. Record key setup, message operations and import leads explicitly. Save both originals, disagreement records and the adjudicated labels. Track unknown role and insufficient context independently from non-crypto.
4. Lock gold labels, matching rules and engine/rule versions before scoring. Keep the held-out results out of rule development. A subsequent mapper change needs a fresh validation set or the previous evaluation clearly labelled as development.

## Scoring rules

| Measure | Denominator and accounting |
|---|---|
| Detection TPR | All adjudicated eligible cryptographic operations in the sampled scope. Unmatched gold calls are misses. Report executable scope limitations by language and additionally show end-to-end coverage over the planned scope. |
| Detection precision | All eligible predicted calls after deduplication. Use one-to-one span matching within the same repository, revision and file. Import leads and inventory-only observations receive separate counts. |
| Role answer coverage | Gold positives with a matched non-unknown role divided by all eligible gold positives. |
| Role accuracy among answers | Correct roles among matched and answered calls with an adjudicated determinate role. Report the size of this subset. |
| End-to-end role accuracy | Correctly detected and correctly classified calls divided by all gold positives with a determinate role. |
| Role abstention | Matched eligible operations with an explicit unknown role divided by matched eligible operations. Report no detection separately. |
| Parser and runtime failures | Count parse failures, tool errors, timeouts and unsupported files by tool and language. Unsupported and failed files must remain visible in the planned-scope accounting. |

Report per repository and per language. Report raw agreement and Cohen's κ for compatible independently assigned categorical labels. Use a 95% repository-cluster bootstrap interval when there are enough independent repositories, with a fixed seed and repository count. With small strata, publish counts and state the uncertainty limitation. Reproduce tool runs on the pinned source and keep logs. Use the established synthetic pilot and JWE fixture only as regression evidence.
