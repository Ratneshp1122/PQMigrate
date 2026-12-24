# D42 | Go certificate evidence in Vault

## D42 - Vault certificate evidence | 21 December 2026

| Scope | D41 | D42 | D42 coverage |
|---|---:|---:|---:|
| Vault | 6/215 | 110/215 | 51.16% |
| Extension including Vault | 11/220 | 115/220 | 52.27% |
| Original 11 scopes | 182/623 | 182/623 | 29.21% |

Replayed 20 scopes on a single engine with matching source ledgers, no added or removed eligible sites, no lost answers and zero reported analysis errors. The extension includes Paramiko again. Keep the groups separate.

Vault produced 786 records across 4,993 files, including 555 import leads, 16 candidates and 215 linked sites. Of 209 previously unresolved parses, 104 (49.76%) gained inferred certificate_identity labels. These include 86 downstream uses and 18 local issuance round trips. Counting downstream evidence only would give 92/215 (42.79%). The 105 remaining unknowns are 60 certificate or collection parses and 45 key parses. All 209 plans retained manual review with no patch.

83 gains came from _test.go files and 21 from other files, including test helpers. The changes measure certificate handling, not private key purpose or independent accuracy. 241 Python tests passed. The separate six-language lab matched 26/26 expected calls, with no unexpected results or hits on four controls.

Next, trace typed returns and cross-file consumers. Validate with independent blinded labels before making accuracy claims. Keep key purpose separate from certificate handling.

## Measurement

Compare D41 and D42 at the same file, line, column, primitive and operation. Count a role answer only for a linked non-configuration observation whose role is known. Keep imports, unlinked candidates and API configurations separate. The 50% threshold for Vault is 108 of 215 sites. The narrower question about the 209 previously unknown sites has a different denominator.

The Vault source is pinned to 1dbd3f21bceca24be1b451bdc071e2d8711686a3. All 209 unresolved observations were X.509 parses. They comprised 161 single certificates, three certificate collections and 45 keys (18 PKCS#8, 12 PKIX, eight PKCS#1 and seven EC private keys).

## Evidence policy

A parsed certificate can serve as a certificate identity in an issuance, trust, identity inspection or lifecycle workflow. The role does not assert successful validation, authentication, a particular key use or a safe replacement algorithm. The operation remains parse. The evidence field records the source line supporting the inference.

| Evidence | Interpretation | Boundary |
|---|---|---|
| Parsed certificate used as the issuing parent or template | Certificate issuance | Check the imported API and argument position |
| DER output from CreateCertificate passed to ParseCertificate | Issuance round trip | Require a local declaration and no intervening reference to that byte variable |
| Trust pool, signature chain check or typed certificate list | Certificate handling | A list does not prove that a chain is valid |
| TLS leaf, certificate identity, validity, policy or equality check | Certificate selection or inspection | A field read does not establish successful authentication |
| Bare parse, unresolved forwarding, raw public key alone or lost binding | Unknown | No recommendation based solely on a parsed object |

These are syntactic, same-block inferences. They do not model arbitrary aliases, goroutines, reflection, build tags, type checking or all possible control-flow paths. A certificate role is broader than a signing or encryption purpose. Report the certificate cohort separately to expose this distinction.

## Controls and reproduction

From the project directory in PowerShell, use the existing Python environment. Replay needs the pinned D41 snapshot directories and Paramiko checkout used locally. Run it once in a fresh output workspace. It refuses to overwrite a previous D42 run. The comparison can be rerun independently on the retained reports.

```powershell
$py = '.\.venv-live\Scripts\python.exe'
& $py -X utf8 -m pytest -q -p no:cacheprovider
& $py -X utf8 scripts/replay_d42.py
& $py -X utf8 scripts/compare_d42.py
```

The worker scans source without executing target applications. The comparator rejects differing source manifests, mixed engine hashes, lost sites, lost answers, unexpected role transitions, remaining errors or any automatic plan for a Vault parse. The 32 new regression cases cover library aliases, issuer parameters, indirect methods, reassignment, shadowing, closures, mutations and unsupported keys. The six-language lab remains a separate synthetic check.

## Interpretation and next validation

The development team selected this repository to improve the scanner. Comparing its outputs after tuning cannot establish independent accuracy. For an independent check, use a blinded sample of both newly resolved and unresolved sites, plus unflagged code in unseen repositories. Keep the evidence and predictions files away from reviewers until their labels are frozen. Score certificate handling separately from key usage and planner correctness. Do not mark test helpers as production solely because their filenames lack the Go test suffix.
