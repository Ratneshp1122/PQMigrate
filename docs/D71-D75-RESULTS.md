# D71–D75 and P01–P05 | Dataset and model experiments

**24 December 2026 · Research environment · D70s scanner unchanged**

## Decision

Keep the rule engine in charge of reported roles. All nine learned alternatives produced false answers on synthetic negative controls. UniXcoder is a candidate for ranking cases in a later experiment. No model output enters the scanner, planner, patch controls or independent review packet.

## Dataset boundary

The [frozen manifest](research/study44/D71_MANIFEST.json) records the input digests. The 57 attempted scopes produced 54 reports with 2,373 eligible observations. Removing the repeated repository/revision/site observation gives **2,372 distinct records** across 20 repository families with eligible operations. Each record has a CBOM reference scoped to its report, a stable asset ID based on repository, site, primitive and operation, and a revision-specific ID with commit and source hash. Moving a call can change its asset ID.

- Java 1,993, Go 293, JavaScript 41, TypeScript 23, Python 12, Rust 10. These are exposed development data and are heavily skewed towards Java.
- Source license file evidence was available at the snapshot root for 314 records. All license decisions remain unverified. Do not redistribute raw data or reviewer excerpts on this basis.
- There are 500 pairs of earlier human responses in quarantine. None is imported as adjudicated truth. The developer, adjudicated and untouched holdout partitions are empty. The 102-case source consistency check remains separate. Family and file-hash checks are a minimum screen for incoming holdouts. Review near duplicates, forks and prior exposure before freezing any future holdout.
- The 72 synthetic pilot cases are separate. Only the 68 parseable cases enter the experimental folds. The four parser failures stay in the accounting. Real-code labels and reviewer decisions did not train any model.

## D72 | Private review

Open [the local reviewer interface](http://127.0.0.1:8752/) on the host machine. The owner-only operational file is `runtime/d75/round1/local-access.json` in the ignored runtime directory. It contains all three access secrets in plaintext. Restrict local filesystem access and never send that file to reviewers. Give each person only their own account details. Use separate browser profiles. This loopback portal is designed for local supervised review. It does not provide remote access or isolate people with shared filesystem access.

1. Assign two different people to reviewer-a and reviewer-b, and an adjudicator. Confirm their prior exposure and record assistance outside the blinded packet.
2. Each person receives all 84 Vault production candidates in a different randomized order. Review the marked operation, source excerpt and context. Answer presence, operation, role and a reason. Use uncertain or unknown when the excerpt does not establish a role. An algorithm field alone is insufficient evidence for a certificate role under this review rubric.
3. Submissions are append-only. The adjudicator cannot see answers until both complete their work. Review both labels and provide a reason for each final decision, including agreements.
4. Freeze only after adjudication. The local export contains original responses, timestamps, per-field raw agreement and Cohen’s kappa, disagreement IDs, final labels, packet hash and a separate file digest. Undefined kappa is null. Freezing does not import those answers into training. Any subsequent corrections require a new round.

The review set is selected from linked operations. It cannot measure missed operations in the whole repository. No person has been represented as having completed this round.

## D73–D75 | Model comparison

Four deterministic group folds use 30 normalized source templates. Grouping removes function names and digits in string literals and keeps identical normalized source together. This is a development diagnostic with related template families. It is separate from the original paper split. Four-way macro-F1 includes unknown as the negative-control class. A correct rejection contributes to total correct. False answers count any non-unknown label on the 16 negative cases.

| Method | Correct including rejections / 68 | Correct among answered | False answers / 16 | Macro-F1 |
|---|---:|---:|---:|---:|
| Current RSA rules | 54 | 38/38 | 0 | 0.8103 |
| Logistic regression | 46 | 40/56 | 10 | 0.6482 |
| Random forest | 40 | 32/48 | 8 | 0.5944 |
| Gradient boosting | 44 | 38/56 | 10 | 0.6232 |
| Linear SVM | 46 | 40/56 | 10 | 0.6482 |
| CodeBERT | 52 | 46/58 | 10 | 0.7572 |
| GraphCodeBERT | 52 | 48/60 | 12 | 0.7439 |
| UniXcoder | 58 | 48/54 | 6 | 0.8704 |
| Graph features | 40 | 34/50 | 10 | 0.5900 |
| API and graph features | 42 | 36/52 | 10 | 0.6096 |

The current rules abstain on the twelve unsupported valid operations and two lowercase rs256 JWT fixtures (sig-jwt-004 and sig-jwt-008). That explains the difference from the historical 40 answered cases. The published labels were left unchanged.

D73 uses import, API, argument, receiver and constant features. D74 uses pinned Microsoft checkpoints, local inference, mean pooling over code tokens and fold-specific logistic classifiers. No model was fine-tuned. GraphCodeBERT was tested as a frozen encoder without its specialized data-flow inputs. Its unused pooler weights are absent in the checkpoint. UniXcoder uses its encoder-only prefix. D75 uses directed AST call, argument and receiver relationships, counts and two-hop features. A GNN was deferred because there is no adjudicated real-code training set. No real-code precision, recall, safety or improvement claim follows from these comparisons.

[Classical results](research/study44/D73_PILOT.json) · [Encoder results](research/study44/D74_PILOT.json) · [Graph results](research/study44/D75_PILOT.json)

## Industry evidence

P01–P02 preserve the D70s counts and expose a dated, source-required capability lookup. Unversioned, conflicting and expired entries stay unknown. The default registry has no verified entries. There are no verified provider version or key-origin bindings in this run. The Go module dependency versions are declarations, not proof of which provider ran.

P03–P05 indexed 16 Vault modules, 356 package paths and 1,682 non-test Go files. The analyzer checks direct same-module imports, typed arguments and returns across one package boundary. The test suite includes ambiguous definitions, constrained builds, cycles, shadowed names, wrong types, reassignments, unsupported receivers and nested modules. This bounded index is not a Go compiler. Build-specific and dynamic dispatch paths require review.

Of 84 production candidates, 67 have declared dependency version context, and all 84 have CODEOWNERS review routing. An owner mapping must match repository, commit and path. No confirmed service owner or deployment configuration was supplied. The local CODEOWNERS file is hashed separately from the scanner manifest.

The [55-site replay](research/study44/P05_VAULT.json) proposed one conditional link. In sdk/helper/certutil/cert_verification.go the fallback parse at line 77 reaches x509verify.Verify at line 83. Its typed certificate parameter is used by VerifyHostname at line 789 of x509verify/verify.go. Both paths are conditional. The proposal stays outside coverage until reviewed. Vault remains at 29/84 production candidates and 126/219 overall. The original cohort remains at 314/623.

[Joined evidence summary](research/study44/D75_JOIN.json) · [Full replay](research/study44/D75_REPLAY.csv) · [Regression](research/study44/D75_REGRESSION.json) · [Bounded subsets](research/study44/D75_SUBSETS.json)

## Reproduction on Windows

Use the project root with the retained D70s snapshots and engine, D41 inputs, earlier human CSV pair, sibling fixture projects and Python 3.12. The ML environment is separate. The download step fetches model files only and requires network access. All source processing stays local.

```powershell
$env:PYTHONUTF8 = '1'
$py = '.\.venv-live\Scripts\python.exe'
$ml = '.\runtime\d75-env\Scripts\python.exe'
# Fresh environment only
& $py -m venv runtime/d75-env
& $ml -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.9.1+cpu
& $ml -m pip install -r research75/requirements-windows.txt
& $py scripts/fetch_d74.py

# D71 and D72
& $py -m research75.dataset
& $ml -m unittest research75.review_checks
# Only if the portal is stopped, in a separate terminal
& $ml -m research75.review

# D73 through D75
& $py scripts/d73_rules.py
& $ml -m research75.models 73
& $ml -m research75.representations
& $ml -m research75.models 75
& $ml -m unittest research75.model_checks
& $py -m research75.go_index
& $py scripts/replay_d75.py
& $py scripts/verify_d70.py --75
& $py -m research75.integrate
& $py -m pytest -q -p no:cacheprovider
```

The full replay invokes the frozen D70s worker. It checks input files, engine digest, site keys, roles, confidence of known answers and reported errors. Three oversize inputs stay recorded. The local research dataset is an overlay and is not deployed to the Spring worker. Repeated frozen exports refuse changed bytes. Use a clean research workspace for a new version.

For optional integrations, pass a JSON array of repository, commit, prefix, service, owner and configuration records to `python -m research75.go_index settings.json`. Then use `python -m research75.integrate bindings.json industry-v2`. The second input supports as_of, registry (a local file path) and bindings containing id, source_sha256, commit, provider, version, source and key_provenance. Each registry entry must have provider, version, observed, expires, source and the applicable capabilities. Keep the default v1 evidence intact.
