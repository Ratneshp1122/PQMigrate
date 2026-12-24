# 44-repository iterative development study

Created 2026-11-02. Active selection: version 2, multilingual. Four batches of eleven. Original version 1 and its documents are preserved in experiments/study44/versions/v1/. All 44 remote HEADs verified and pinned in experiments/study44/repositories.lock.json. Verification is not cloning, license approval, scanning or accuracy validation. No batch has been scanned yet.

## Cycle for each batch
1. Acquire exact pinned commits without running target code, hooks, installers or build scripts. Record licenses, source hashes, forks, vendored code, generated files and duplicate families. If a target is inaccessible or outside scope, record the failure; any replacement requires a dated manifest amendment.
2. Freeze PQMigrate source snapshot (including relevant dirty and untracked source), environment, baseline versions and rules. Keep gold packets away from prediction output.
3. Enumerate the same eligible source-file set for every tool. Distinguish production, test, example, generated and dependency code. Preserve exclusions. Consumers in all five language groups may invoke crypto indirectly; absence of direct primitive calls is a result, not grounds for removing a repository.
4. Run PQMigrate and comparable discovery baselines: import/primitive lookup, regex calls, AST matching, Semgrep, and CryptoScan where reproducible. Internal baseline coverage currently exists only for Python; Go equivalents and common real-code normalization remain prerequisites. Mark unsupported engines/cells rather than substitute empty predictions. REA stays out: no authorized binary target.
5. Normalize findings to call spans. Keep inventory leads distinct from operations, role answers and planner decisions. Save raw predictions, full logs, engine errors, wall times and timeout outcomes. An external-only hit is a candidate gap until source review confirms it.
6. After eleven repository attempts, produce a batch report and review candidate gaps. Count actual completed scans and failures separately; eleven attempts are not automatically eleven successful scans.
7. Enter confirmed issues and feature proposals in backlog.csv with source evidence, scope and acceptance criteria. Prioritize safety regressions, missing supported operations, then broader scope. Do not optimize to a target true-positive count.
8. Implement selected changes, add paired regression tests, and retest the SAME pinned batch. Record before/after source versions and per-repository changes. Rerun all earlier batches for regression checks; retain old evidence directories.
9. Mark implemented_verified only after its acceptance evidence exists. A passing unit test alone does not establish real-code accuracy or a safe migration recommendation.
10. Close the iteration with unresolved items and start the next eleven on the frozen updated implementation.

## Evaluation boundary
All 44 repositories become development/exploration data once used to guide changes. A future batch may supply a prospective pre-update measurement only if it has not been inspected earlier and labels/source versions are frozen; it stops being held-out once used for tuning. Do not report post-fix results as unseen generalization. Reserve a separately selected untouched repository-family cohort for final claims.

Six repositories were already exposed: PyJWT, Paramiko, cryptography, golang-jwt, go-jose and golang/crypto. Repository dependencies are not independent samples by default. Group related implementations/forks and inspect duplication before statistical analysis. The purposive corpus overrepresents crypto-related software; do not claim it represents all GitHub.

Gold: independently review complete sampled files/functions to establish missed-operation denominators. The existing 500 candidate labels require adjudication and are a different sample. No bulk prediction count is TPR. Report candidate-conditioned and complete-scope metrics separately. Follow EVALUATION_PROTOCOL_V1.md; expand it by a versioned amendment before real-code harness changes.

## Logbook policy
LOGBOOK.md is chronological; append entries rather than rewriting history. backlog.csv is the current issue state; every status transition must also be appended to change_events.csv. Use proposed -> source_confirmed -> implementing -> implemented_unverified -> implemented_verified, or deferred/rejected. Record failures and rollbacks. Keep reviewer identities/contact details out of public evidence.

## Version 2 scope amendment

User-authorized on 2026-11-02 before Batch 1. Composition: Python 10, Go 10, Java 8, JavaScript/TypeScript 8, Rust 8. Retained repositories keep their v1 pins; newly added repositories use verified remote HEAD commits. Remote verification does not establish license suitability, code content or analysis support; checkout inspection remains pending.

Every batch includes 2 Java, 2 JS/TS and 2 Rust repositories. Batches 1 and 3 contain 3 Python and 2 Go; batches 2 and 4 contain 2 Python and 3 Go. Intended context categories are selection hypotheses to verify during source acquisition. Group duplicate/fork families before metrics; RustCrypto, noble and shared crypto dependencies need particular inspection.

PQMigrate currently has bounded Python/Go analysis. Java, JS/TS and Rust semantic mapping is not implemented. External discovery for these languages requires separately validated rules and pinned tools; current custom Semgrep rules cover only Python/Go. Mark unsupported language/engine combinations explicitly, retain their counts in overall coverage and report supported-scope metrics separately. No five-language accuracy claim is authorized by manifest inclusion.

EVALUATION_PROTOCOL_V1.md and its checksum remain unchanged. This scope amendment expands the future corpus, not past results or label meanings. Baseline capabilities, file policy and rule versions must be frozen in a later execution protocol before scans. All 44 remain development data; final held-out evaluation is separate.

## Batch manifest

### Batch 1

| Repository | Analysis language | Intended context |
|---|---|---|
| [jpadilla/pyjwt](https://github.com/jpadilla/pyjwt/tree/16231abfd1d8eab4953e8779b3017b859c88565e) | Python | JWT |
| [paramiko/paramiko](https://github.com/paramiko/paramiko/tree/0e9ccb91e0f9a68f2587233d523ad7fe46e730fe) | Python | SSH |
| [pyca/cryptography](https://github.com/pyca/cryptography/tree/c940529ac2f232f22b7d5fe92e7b35324f1bb484) | Python | primitives |
| [go-jose/go-jose](https://github.com/go-jose/go-jose/tree/59611a121c781925dee4b9706bd75408b470a596) | Go | JOSE |
| [golang-jwt/jwt](https://github.com/golang-jwt/jwt/tree/9a618efd06fc5036c19970cdbb1af8d0f802cc49) | Go | JWT |
| [bcgit/bc-java](https://github.com/bcgit/bc-java/tree/1c8066db560603a241cef944819deac207eef666) | Java | primitives |
| [jwtk/jjwt](https://github.com/jwtk/jjwt/tree/fb71496164c71442d08adec4571d9616ed5e1b8d) | Java | JWT |
| [panva/jose](https://github.com/panva/jose/tree/c9b739c8d3ef22303cf4c02968d8765ae770ed91) | JavaScript/TypeScript | JOSE |
| [auth0/node-jsonwebtoken](https://github.com/auth0/node-jsonwebtoken/tree/b924272f29192e12926b5414546f7c5bfcc9579d) | JavaScript/TypeScript | JWT |
| [rustls/rustls](https://github.com/rustls/rustls/tree/8dca43ed9ed13f8b4507a3febcb55e2a7bfb02f0) | Rust | TLS |
| [briansmith/ring](https://github.com/briansmith/ring/tree/840167e18e4fa837eb48de46500454a616a15a6e) | Rust | primitives |

### Batch 2

| Repository | Analysis language | Intended context |
|---|---|---|
| [authlib/authlib](https://github.com/authlib/authlib/tree/cfeddfb727c1b1bf6dde4042c03ee7654e248ba1) | Python | OAuth JOSE |
| [Legrandin/pycryptodome](https://github.com/Legrandin/pycryptodome/tree/93cf0e0a678ec2842381086048b43b070161d0a6) | Python | primitives |
| [golang/crypto](https://github.com/golang/crypto/tree/30a33513ff6dc70af58e35680e54167d239ce419) | Go | primitives protocols |
| [FiloSottile/age](https://github.com/FiloSottile/age/tree/b74dce4cdbe35b5e5f66c06d9612b72f89028758) | Go | file encryption |
| [getsops/sops](https://github.com/getsops/sops/tree/91eacd394a512ca4b3c999eef679be97bca95bce) | Go | secret encryption |
| [spring-projects/spring-security](https://github.com/spring-projects/spring-security/tree/00a093fcbcd5ff9382da161f802d4c9c89b58d22) | Java | application security |
| [keycloak/keycloak](https://github.com/keycloak/keycloak/tree/753cace5c7e6f8a6b065ec3de03b2429b1be1f8c) | Java | identity platform |
| [digitalbazaar/forge](https://github.com/digitalbazaar/forge/tree/2bd5146c042aabcba86977372befbd80f89c418e) | JavaScript/TypeScript | primitives certificates |
| [brix/crypto-js](https://github.com/brix/crypto-js/tree/ac34a5a584337b33a2e567f50d96819a96ac44bf) | JavaScript/TypeScript | symmetric hash |
| [dalek-cryptography/curve25519-dalek](https://github.com/dalek-cryptography/curve25519-dalek/tree/97a020d185970839ed1d3f3a5c22aca816631786) | Rust | curve primitives |
| [RustCrypto/signatures](https://github.com/RustCrypto/signatures/tree/25e6bf946725ace2af69b15874c29131acc7db60) | Rust | signature primitives |

### Batch 3

| Repository | Analysis language | Intended context |
|---|---|---|
| [django/django](https://github.com/django/django/tree/308b6d6ac0927d2095d380c84d9c7d101c851d4f) | Python | web signing |
| [urllib3/urllib3](https://github.com/urllib3/urllib3/tree/c5347bbd39203d68d7b0e3ffb83ced3e3b4b9109) | Python | TLS transport |
| [ronf/asyncssh](https://github.com/ronf/asyncssh/tree/0a98d32f3c63070036e2a5faf6b8a4b742c0d39e) | Python | SSH |
| [tailscale/tailscale](https://github.com/tailscale/tailscale/tree/57ca6e1e2aeaa8794911c355c124c390e17dcd40) | Go | network identity |
| [hashicorp/vault](https://github.com/hashicorp/vault/tree/75b8e801d231a09f69547c0ad24011799c08a349) | Go | secrets platform |
| [apache/mina-sshd](https://github.com/apache/mina-sshd/tree/fc47398a278849349df64dbe7affec01365bfc4a) | Java | SSH |
| [apache/httpcomponents-client](https://github.com/apache/httpcomponents-client/tree/ad415f37a71a3503958df5bba58d4a420120c1a0) | Java | TLS consumer |
| [paulmillr/noble-curves](https://github.com/paulmillr/noble-curves/tree/e7316eb26d4d052bd6786cd954c1ed33b8484ec0) | JavaScript/TypeScript | curve primitives |
| [paulmillr/noble-hashes](https://github.com/paulmillr/noble-hashes/tree/17cbd0b0c9fad101aa03fe0a45035e98e917640c) | JavaScript/TypeScript | hash KDF |
| [RustCrypto/hashes](https://github.com/RustCrypto/hashes/tree/23d8e40e4b8f9e11e43dc86d50ef88c78495dd3e) | Rust | hash primitives |
| [RustCrypto/AEADs](https://github.com/RustCrypto/AEADs/tree/2f08b6c106e3037ef3a673eb663a6cdfbafc721c) | Rust | authenticated encryption |

### Batch 4

| Repository | Analysis language | Intended context |
|---|---|---|
| [psf/requests](https://github.com/psf/requests/tree/3c7baaa05ab4aa49cc819ce3a819d260de19c157) | Python | TLS consumer |
| [certbot/certbot](https://github.com/certbot/certbot/tree/138defe9c7c68ceb29a66cbd5f3a346567139211) | Python | ACME certificates |
| [go-acme/lego](https://github.com/go-acme/lego/tree/54679098948d4bae957fafc02ea1ee4621bf1242) | Go | ACME TLS |
| [grpc/grpc-go](https://github.com/grpc/grpc-go/tree/bc90736a6fadc41582f9a23fb955bb66088f1bb8) | Go | RPC TLS |
| [coreos/go-oidc](https://github.com/coreos/go-oidc/tree/c914bd380327a5a3a81403774d1a5d5b73772ce7) | Go | OIDC verification |
| [tink-crypto/tink-java](https://github.com/tink-crypto/tink-java/tree/b4fad9c64d8dbcf0d71fae441515bd9899222225) | Java | crypto abstraction |
| [auth0/java-jwt](https://github.com/auth0/java-jwt/tree/1d589a4c1c3ca3ed56dd453be7a8a55b6f41dde0) | Java | JWT |
| [openpgpjs/openpgpjs](https://github.com/openpgpjs/openpgpjs/tree/8bc35df4887933a3b2661e3741b33ba5f347b935) | JavaScript/TypeScript | OpenPGP |
| [nodejs/undici](https://github.com/nodejs/undici/tree/f0719c4d2148181d850f1ca486fbb8042dfbd01e) | JavaScript/TypeScript | TLS consumer |
| [sfackler/rust-openssl](https://github.com/sfackler/rust-openssl/tree/02e811b34f5812dc03269b5d92e015b67bf120f1) | Rust | OpenSSL bindings |
| [seanmonstar/reqwest](https://github.com/seanmonstar/reqwest/tree/8e1c8061e5dd936762dcef08a64ef2cff584b295) | Rust | TLS consumer |
