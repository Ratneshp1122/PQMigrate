# PQMigrate | D151–D200 engineering and research roadmap

**Proposed work.** Each ID is an acceptance checkpoint, not a calendar day. D150 is the last measured checkpoint. The objective is to demonstrate an evidence-backed migration in two real applications, then show that the result can be reproduced, monitored and reversed.

## Starting evidence and first decision

The [D150 replay](research/study44/D150_REPLAY.csv) covered 54 public projects, 44 complete and 10 partial. It returned 618 role answers across 828 linked operations (74.64%). The only additional answer over D110 came from a Boulder test file. The [portfolio](research/study44/D150_PORTFOLIO.json) contains 274 review directions and 554 mapping abstentions. **344 operations already have a role but no review direction.** Start by auditing these separately from the 210 unknown roles. Some are out of scope or legitimately require more evidence. Do not reward a rule for converting an abstention into an unsupported recommendation.

The 54 repositories are exposed development data. Keep their original snapshots, the older 623-operation cohort and any future unseen evaluation separate. Never infer recall from a list of findings. The [D150 release assessment](research/study44/D150_RELEASE.json) remains on hold.

## Working sequence

Plan for roughly 24–36 focused solo engineering weeks, with the research lane capped at one day a week. This estimate assumes access to a staging environment. External review, partner approvals and hardware queues may extend it. Re-estimate after D160 and D180. Start recruiting independent reviewers and requesting permission for the two demonstration applications at D151. Use maintained local forks or team-owned applications until those permissions arrive.

| Checkpoints | Indicative weeks | Decision |
|---|---|---|
| D151–160 | 1–6 | Which production uses can be resolved with defensible evidence? |
| D161–170 | 7–11 | Which assets have an actionable plan, which should be retained, and which require review? |
| D171–180 | 12–19 | Can two maintained applications migrate and roll back in staging? |
| D181–190 | 20–25 | Can automation reduce review effort without granting the model deployment authority? |
| D191–196 | 26–30 | Does the deployment preserve access boundaries and recover from failures? |
| D197–200 | Research alongside the above, final review in weeks 31–36 | What can be reproduced independently, and what may be released? |

## D151–D160 | Production semantic analysis

| ID | Work and acceptance evidence |
|---|---|
| D151 | Freeze a production-only manifest. Classify generated, vendor, example, benchmark and test paths explicitly. Preserve the ten partial reports. Record language, revision, source hash and exclusion reason. |
| D152 | Build an evidence funnel from the 828 sites. Reconcile 210 unknown roles, 344 answered without direction and 274 directions. Break down by production status, language and operation. |
| D153 | Define a common operation representation for Python, Go, Java, JS, TS and Rust. Include symbol identity, span, receiver, use, confidence, alias provenance and uncertainty. Test round trips. |
| D154 | Trace parsed X.509 objects in Boulder, Smallstep and CFSSL to certificate validation, identity and chain consumers. Reject parsing-only and reassignment controls. |
| D155 | Track key objects through local aliases, return values and parameters. Stop on mixed usage, unknown storage and escaping references. Emit the complete source path for every promoted answer. |
| D156 | Resolve Go interfaces and cross-package calls against build context. Reject multiple implementors without evidence. Test build tags, shadowing and cycles. |
| D157 | Resolve Java provider factories, injected interfaces and JCA key consumers. Test overloaded calls and unknown providers against production paths. |
| D158 | Trace Python wrappers, Node and Web Crypto objects and selected Rust trait calls. Keep dynamic dispatch unresolved when the callee is uncertain. Include one positive and two negative controls per supported pattern. |
| D159 | Link framework configuration and runtime observations to source candidates using stable asset IDs. Demonstrate a database TLS client and JWT verifier. Runtime-only leads stay outside static counts. |
| D160 | Replay all 54 revisions and compare every previous site, confidence and evidence path. Publish a production-only delta and separately report new, missing and changed sites. Investigate every lost or changed high-confidence answer. |

## D161–D170 | Mapper 3.0 and BNB-inspired readiness

| ID | Work and acceptance evidence |
|---|---|
| D161 | Add reason codes for unknown role, unknown algorithm, unsupported operation, out of scope, conflicting evidence and missing provider. Account for all 554 prior abstentions. |
| D162 | Separate inventory-only, retain under policy, review, redesign, lab candidate and abstain. Test known symmetric and hash uses without forcing asymmetric replacements. |
| D163 | Version standards, protocol rules and provider observations independently. Resolve a rule by date and environment. Block ambiguous, expired and revoked evidence. |
| D164 | Implement provider adapters for observed OpenSSL, JCA and one approved KMS environment. Record API, version, parameter set and tested capability. Distinguish advertised support from observed deployment. |
| D165 | Implement signature and PKI playbooks with issuer, trust-store, verifier, key-usage, certificate-size and rollback constraints. Require explicit algorithm and protocol support. |
| D166 | Implement TLS and key-establishment playbooks. Distinguish authenticated negotiation, key transport and bulk encryption. Require peer and wire-format evidence. Keep raw RSA encryption outside direct KEM substitution. |
| D167 | Import a service catalogue and validated owner attestations. Bind evidence to tenant, revision and expiry. Removing an owner or changing a provider must reopen the affected decision. |
| D168 | Enforce prerequisite waves across consumers, providers and issuers. Simulate a missing verifier, vendor delay, cycle and rollback failure. No dependent may advance while blocked. |
| D169 | Publish layer readiness, least-ready dependencies, reason counts and a before/after CBOM diff. Unknown, unobserved and verified remain distinct. |
| D170 | Replay Mapper 3.0 against frozen decisions. Review changed advice blind to the originating rule where possible. Publish disagreements, overrides, evidence age and approval status. No safety claim without adjudicated labels. |

## D171–D180 | Two actual application demonstrations

Use a maintained application with a real caller and a separate consumer for each demo. Record repository, license, exact base SHA, owner and test contract before changes. Exclude the D140 selector fixture from this milestone. Never send a patch upstream without owner approval.

| ID | Work and acceptance evidence |
|---|---|
| D171 | Select application A, a signed artifact publisher and independently deployed verifier. Establish the classical baseline, compatibility matrix, API contract and rollback point. |
| D172 | Select application B, a mutually authenticated client and service using a provider-supported hybrid TLS group. Freeze versions, traffic fixtures, authentication and fallback policy. Record a blocker if unsupported. |
| D173 | Add an AST-aware application-specific patch plan with source digest and dependency lock checks. Reject stale, generated or unrelated code. Generate a local review branch. |
| D174 | Implement A's ML-DSA adapter through an established provider, with explicit format version and key identifiers. Preserve old artifact verification under the approved transition policy. |
| D175 | Exercise A across separate processes and two compatible implementations. Test wrong key, altered content, unsupported format, key rotation and rollback. Archive public evidence only. |
| D176 | Configure B through the supported TLS provider. Record the negotiated group on both endpoints. TLS version or cipher suite alone is insufficient. |
| D177 | Exercise B with legacy and upgraded peers, certificate rejection, strict-mode refusal and recovery. Check application responses, not just connection success. |
| D178 | Compare baseline and migrated application latency, throughput, memory, CPU, certificate or message size and errors. Freeze workload, hardware and budget before measuring. Report p50, p95 and p99 over repeated runs. |
| D179 | Rehearse canary rollout, approval, stop conditions and restoration of both applications. Verify original hashes, data readability, service health and old-client behaviour. |
| D180 | Package two reproducible demos with local diffs, tests, dependency versions, signed evidence and rollback recordings. Invite an independent operator to reproduce each. Record any missing evidence as an open gate. |

## D181–D190 | MLOps and bounded autonomous operations

The model proposes a structured job. A deterministic policy service validates tenant, action, inputs, budget and expiry. A queue dispatches an isolated worker. The verifier records evidence and a human reviews consequential changes. The model receives no shell, provider secret, production key or deployment token.

| ID | Work and acceptance evidence |
|---|---|
| D181 | Create a versioned dataset registry linking labels, reviewer provenance, licenses and duplicate families. Freeze disjoint development, calibration and unseen partitions before training. |
| D182 | Reproduce rule-only and classical ML baselines before retraining code or graph models. Store environment, seed, features, model digest and per-family results. |
| D183 | Calibrate role suggestions on separate data. Compare risk versus coverage by language. Unknown families and conflicting evidence must abstain. |
| D184 | Add a model registry and promotion policy. Require provenance, evaluation, approval and a tested previous model. Keep inference in shadow mode until independent gates pass. |
| D185 | Build a read-only triage agent that groups unresolved evidence and drafts questions. Require source-span citations. Treat repository text and tool output as untrusted data. |
| D186 | Add an operations agent with a closed action list for health checks, bounded retries, duplicate suppression and quarantine of failing jobs. Enforce cost ceilings, rate limits and a stop switch outside the agent. |
| D187 | Add a validation agent that requests fixed sandbox tests for approved playbooks. No arbitrary commands, dependency installation from targets, network access or direct writes. |
| D188 | Connect drift alerts to new review tasks and candidate retraining runs. Never auto-label evaluation cases or promote a new model on its own output. |
| D189 | Exercise malicious instructions in source comments, stale approvals, cross-tenant requests, unavailable models, duplicate messages and retry loops. Verify no unauthorized actions and preserve the decision log. |
| D190 | Run a shadow comparison against deterministic triage. Measure minutes per reviewed site, false escalations, missed blockers, cost per case and recovery time. Disable the agent if it adds risk without measurable value. |

## D191–D196 | Production security and operations

Security starts at D151. These checkpoints test the integrated deployment. Use least privilege, private-by-default storage, source retention limits and an auditable approval trail throughout.

| ID | Work and acceptance evidence |
|---|---|
| D191 | Threat-model acquisition, parsers, evidence storage, models, runners, APIs and UI. Define data classification, retention, deletion and incident ownership. |
| D192 | Integrate an approved enterprise identity provider, MFA, scoped roles and short-lived workload identity. Verify logout, expiry, rotation, revocation and denied cross-tenant access. |
| D193 | Integrate a read-only private repository connector with tenant-scoped installation credentials. Test revision pinning, revoked access, redaction and deletion on a tenant-owned test repository. |
| D194 | Harden the runner and delivery chain. Pin images and build actions, verify dependencies and provenance, isolate tenants and networks, enforce resource quotas and test restoration of a signed package. |
| D195 | Exercise multi-host worker loss, queue redelivery, storage outages, overload, evidence recovery and disaster restoration. Record observed recovery time and data loss against pre-agreed limits. |
| D196 | Conduct an independent staging security review and close material findings. Rehearse emergency suspension of workers, agent actions and approval tokens. Preserve retest evidence. |

## D197–D200 | Separate quantum research and release review

| ID | Work and acceptance evidence |
|---|---|
| D197 | Preregister a separate quantum information study on how device noise affects preparation and measurement fidelity of a small set of public, non-secret states. Define a fixed shot budget, circuit families, seeds and hypotheses. |
| D198 | Run ideal and noisy Qiskit Aer circuits at 2, 4, 8 and 10 qubits. Compare basis and superposition preparations using matching measurement bases. Record depth, gate counts, distributions and uncertainty. |
| D199 | Repeat a feasible subset on authorized quantum hardware if access and cost permit. Log backend calibration, transpilation, shots and execution time. Label simulation and hardware results separately. Keep encryption and security claims out of this experiment. |
| D200 | Review the two application demos, independent benchmark, security assessment and recovery evidence. Issue a scoped pilot or a documented hold. Publish the quantum study separately. It is not a dependency for the migration product. |

## Release scorecard

- **Engineering:** zero unexplained high-confidence regressions. Publish scope exclusions, timeouts, incomplete scans, version changes and test-only gains. Aim for 80% fixed-cohort coverage as a development target only. At 828 sites this requires 663 answered, 45 more than D150.
- **Independent evaluation:** use the existing minimum of 300 adjudicated unseen cases across at least 75 independent families. Target 500 cases for the broader research milestone. Two independent blinded reviewers and a separate adjudicator are required by the current evaluation workflow. Report role precision of at least 95%, operation recall of at least 85% and false advice below 2% as targets. Publish denominators, uncertainty, failures, decision coverage and family-level intervals. A solo audit remains development evidence.
- **Operations:** no autonomous production changes, no unapproved external sends, no secret material in reports, no model-generated gold labels. Require human approval for patch application, key operations, model promotion and deployment. Record approvals against exact evidence and invalidate them when inputs change.
- **Dependencies outside the repository:** obtain application and staging permissions, provider access, enterprise identity configuration, reviewers and an independent security assessment. Start with public development sources and local lab credentials. Quantum hardware is optional.

## Design references

[BNB readiness tracker](https://pqc.bnbchain.org/web2/) · [NIST FIPS 203](https://csrc.nist.gov/pubs/fips/203/final) · [NIST FIPS 204](https://csrc.nist.gov/pubs/fips/204/final) · [NIST Secure Software Development Framework](https://csrc.nist.gov/pubs/sp/800/218/final) · [OWASP excessive agency](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/) · [IBM Qiskit Aer simulation](https://quantum.cloud.ibm.com/docs/en/guides/simulate-with-qiskit-aer)
