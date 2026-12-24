# Adjudicating the 500 candidate annotations

Use review-artifacts/research-2026-11-02/disagreements.csv. The original A and B files must remain unchanged. The user confirmed on 2026-11-02 that A and B-reviewed were independent submissions. Agreement was computed before adjudication.

1. Assign an adjudicator who can inspect the source; record their identifier. Ideally use a third reviewer. If A and B reach consensus together instead, disclose that procedure.
2. Locate each candidate at its pinned revision using the original packets. Read the full function and relevant callers, not only the selected line. Do not open PQMigrate predictions.
3. Review presence first, then operation, role and context. An import alone is not a call operation. A named method alone does not prove a cryptographic receiver. Encrypting random bytes alone does not prove key transport.
4. Discuss each disagreement and record the final label and source-backed reason. Use uncertain when evidence is insufficient; do not force agreement. Free-text context differences may be equivalent and need semantic review.
5. Review agreed rows for scope consistency as well; agreement is not proof of correctness. When a final label changes an originally agreed field, add a separate correction record rather than hiding it.
6. Produce one adjudicated row per original candidate ID with provenance, original labels, final labels, adjudicator and rationale. Check presence/operation/role consistency and schema validity.
7. Freeze and hash final labels before joining predictions. Retain original agreement statistics, not artificially perfect post-consensus agreement.

The packet was candidate-selected. It cannot establish recall across all cryptography in a repository. A separate complete-function/file enumeration and fresh repository-family holdout are needed for that claim. Experts contacted for guidance are not annotators unless they explicitly participate.
