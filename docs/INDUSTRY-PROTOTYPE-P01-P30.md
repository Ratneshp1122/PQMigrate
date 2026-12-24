# PQMigrate industry prototype | P01–P30

**Revised 24 December 2026 · Proposed work · Baseline D70s**

The next demonstration should answer a practical question. If an application accepts a JWT from an external identity service, which team can change the signing algorithm, which verifiers must be upgraded first, and what evidence would prove the change worked?

## What changes after D70s

Keep the existing scanner, CBOM export, evidence graph, planner and Spring dashboard. Extend them with ownership, observed use and validation history. Cross-package Go tracking stays in the first week. A detected algorithm alone cannot establish who controls it or whether it ran.

| Reference | Design decision | Boundary |
|---|---|---|
| [Cloudflare JWT discovery](https://developers.cloudflare.com/ssl/post-quantum-cryptography/jwt-discovery/) | Correlate application and verifier evidence with aggregated issuer and algorithm observations. Start with an offline export. | Observed headers do not prove valid signatures or issuer control. No credentials, token bodies, raw tokens or user claims in stored evidence. |
| [BitGo’s dated roadmap](https://www.bitgo.com/resources/blog/bitgo-quantum-readiness-a-dated-roadmap-starting-with-over-115-000-btc-already-migrated/) | Separate exposure reduction, provider readiness, deployment and verification. Assign a responsible team and explicit prerequisites to each action. | BitGo’s wallet milestones belong to its own environment. Defer custody, wallet changes and physical HSM integration. |
| [BNB Chain roadmap](https://pqc.bnbchain.org/) and [Web2 tracker](https://pqc.bnbchain.org/web2/) | Track components by layer. Separate capability, transport, identity and research-dependent work. Display the least-ready dependency. | Draft proposals and vendor support are distinct from deployment. No blockchain implementation is required. |

This is a proposed demonstration schedule. The [engineering roadmap](D71-D100-ROADMAP.md) governs D milestones. Prototype dates assume dedicated capacity and do not promise a release.

## Calendar

D numbers are planned work packages. Dates assume one focused weekday per package in Pune, starting 28 December. Reserve 1 and 26 January and 4–5 February for holidays or conference commitments. Adjust for institute availability. These are internal targets. If an acceptance check fails, retain the last verified state and move dependent tasks.

| Workdays | Dates | Implementation and acceptance check |
|---|---|---|
| P01–P02 | Dec 28–29 | P01 freeze the D70s comparison, define a stable asset ID and evidence record. P02 attach versioned provider capabilities, provenance, expiry and CBOM references. A repeated import must preserve IDs and unknown versions must stay unknown. |
| P03–P05 | Dec 30–31, Jan 4 | P03 index Go module paths, imports and aliases. P04 trace a typed key argument and a returned key across one package boundary. P05 join dependency versions, configuration and service ownership. Reject shadowed names, ambiguous builds, cycles and unsupported dispatch. Replay Vault’s 55 unanswered production candidates. |
| P06–P08 | Jan 5–7 | P06 define an allowlisted aggregate JWT import. P07 ingest synthetic exports and optionally an authorized Cloudflare GraphQL export. P08 correlate service, issuer, algorithm, count and time window with source evidence. Reject token-bearing fields before logging. Test duplicates, missing issuers, conflicting algorithms and stale windows. |
| P09–P11 | Jan 8, 11–12 | P09 connect service, library, provider and external issuer nodes. P10 distinguish configured TLS support from an observed negotiation using authorized local fixtures. P11 identify the controlling team or abstain. Prove that an external signing change is assigned to the issuer and verifier compatibility to the application team. |
| P12–P14 | Jan 13–15 | P12 record exposure, retention requirements, evidence quality and missing context. P13 classify work as application, dependency, configuration, provider or external coordination. P14 implement reviewable state changes with actor, reason and timestamp. A capability declaration cannot mark a deployment verified. |
| P15–P17 | Jan 18–20 | P15 create a migration prerequisite graph separate from the observation graph. P16 group cycles and order remaining tasks. P17 expose blockers, impact and rollback prerequisites. Test shared providers, incompatible clients, vendor delays and cycles. No plan may schedule issuance ahead of required verifiers. |
| P18–P20 | Jan 21–22, 25 | P18 add component-by-layer readiness to the dashboard. P19 display evidence age, unknowns, least-ready component and assigned team. P20 rehearse the demo with a blocked external issuer and an actionable local dependency. Link every decision to its evidence. |
| P21–P22 | Jan 27–28 | P21 run matched static-only and correlated comparisons. P22 freeze the **22-day prototype** and demonstration record. Report runtime-only leads separately. No real-traffic claim from synthetic exports. |
| P23–P25 | Jan 29, Feb 1–2 | P23 select one supported local provider or TLS configuration fixture. P24 test compatibility, failed negotiation and unsupported clients. P25 rehearse rollback and verify the restored state. An unavailable provider results in a documented blocker. No production changes. |
| P26 | Feb 3 | Freeze the conference demonstration and offline fallback. Preserve the accepted manuscript’s original evidence. Label subsequent engineering results separately. |
| P27–P28 | Feb 8–9 | P27 detect drift through repeat imports and scans. P28 compare before and after evidence, reject stale validation and reopen regressed items. Test repeatability and missing telemetry. |
| P29–P30 | Feb 10–11 | P29 rerun the frozen suites, check prior answers, compare dashboard records and document failures. P30 publish the internal evaluation packet, including limitations and independent-review status. Hold unsupported claims and production releases. |

## Walkthrough for P22

1. A Go service calls a middleware package. The package verifies JWTs. A separate provider issues them. Link the call path to the verification library and its version.
2. Import a fixture showing the issuer and RS256. Mark it observed. Retain unknown ownership until configuration or an approved service register resolves it.
3. If the signing service is external, open a coordination task. Check both the gateway and application verifier before proposing an issuer change. If either lacks support, show the blocking dependency.
4. Demonstrate a compatible path and a blocked path. Use a separate local fixture for the rollback exercise. A passing TLS test proves nothing about JWT signature migration.

## Evaluation in parallel

- **P01–P05:** freeze the review rubric before tuning. Resolve the two metadata-only cases separately. Preserve the [102-site audit](research/study44/D70s_EVIDENCE_102.csv). Arrange blinded review of production cases with control examples and an unseen repository split. Do not expose predicted roles or the evidence ledger to annotators.
- **P06–P22:** compare identical repositories and time windows across source only, source plus dependency/configuration evidence and the full correlated pipeline. Record parser failures, skipped inputs, data availability and duplicates. A runtime-only observation cannot increase the fixed source numerator.
- **P23–P30:** report confirmed controlling-layer matches divided by adjudicated answers, answer coverage over eligible cases, unsupported advice, safe abstentions and failed rollbacks per attempt. Record verified migrations over approved in-scope assets and list blocked assets separately. Use repository-level uncertainty intervals when independent labels and enough repositories exist. Without independent labels, report descriptive counts only.

| Frozen D70s measure | Starting value | Comparison rule |
|---|---:|---|
| Original source sites | 314/623 | Retain every site. Review any changed prior answer. |
| Vault production candidates | 29/84 | Prioritize the remaining 55. Keep the path filter frozen. |
| Bouncy Castle production candidates | 186/186 | Check missed operations separately. This is conditional coverage. |
| Previous evidence audit | 100 supported, 2 pending rubric review | Automated, unblinded. Independent review remains open. |
| Replay and tests | 838 tests, 20 primary scopes, 37 additional attempts | Preserve failure accounting, including 10 partial and 3 size-limited runs. |

## Research buffer

The [NIST 7th PQC Standardization Conference call](https://csrc.nist.gov/csrc/media/events/shared/call_for_papers-7th-pqc-2027.pdf) accepts preliminary work and case studies. Submission closes **1 March 2027**. The event has no formal proceedings.

| Dates | Decision |
|---|---|
| Feb 12–19 | Prepare a migration case study with matched comparisons, negative controls, evidence provenance and limitations. Use a preliminary report if labels are incomplete. |
| Feb 22–24 | Request faculty and co-author review, check overlap with prior submissions, permissions and reproducibility. |
| Feb 25–26 | Internal submission target after approval. Leave March 1 as contingency. |

 See [D70s reproduction](D70s-REPLAY.md) and the [engineering logbook](research/study44/LOGBOOK.md).
