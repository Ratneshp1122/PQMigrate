# 44-repository iterative development study

Created 2026-11-02. Four batches of eleven. All 44 remote HEADs verified and pinned in experiments/study44/repositories.lock.json. Verification is not cloning, license approval, scanning or accuracy validation. No batch has been scanned yet.

## Cycle for each batch
1. Acquire exact pinned commits without running target code, hooks, installers or build scripts. Record licenses, source hashes, forks, vendored code, generated files and duplicate families. If a target is inaccessible or outside scope, record the failure; any replacement requires a dated manifest amendment.
2. Freeze PQMigrate source snapshot (including relevant dirty and untracked source), environment, baseline versions and rules. Keep gold packets away from prediction output.
3. Enumerate the same eligible source-file set for every tool. Distinguish production, test, example, generated and dependency code. Preserve exclusions. Python/Go consumers may invoke crypto indirectly; absence of direct primitive calls is a result, not grounds for removing a repository.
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

## Batch manifest

### Batch 1

| Repository | Language | Intended context |
|---|---|---|
| [jpadilla/pyjwt](https://github.com/jpadilla/pyjwt/tree/16231abfd1d8eab4953e8779b3017b859c88565e) | Python | JWT |
| [paramiko/paramiko](https://github.com/paramiko/paramiko/tree/0e9ccb91e0f9a68f2587233d523ad7fe46e730fe) | Python | SSH |
| [pyca/cryptography](https://github.com/pyca/cryptography/tree/c940529ac2f232f22b7d5fe92e7b35324f1bb484) | Python | primitives |
| [authlib/authlib](https://github.com/authlib/authlib/tree/cfeddfb727c1b1bf6dde4042c03ee7654e248ba1) | Python | OAuth JOSE |
| [mpdavis/python-jose](https://github.com/mpdavis/python-jose/tree/018b310ddb8b50dcfd09a0c152117835a21dd656) | Python | JOSE |
| [latchset/jwcrypto](https://github.com/latchset/jwcrypto/tree/c11f67ad2208a057ac7ce8a72a086cd09196c2df) | Python | JOSE |
| [go-jose/go-jose](https://github.com/go-jose/go-jose/tree/59611a121c781925dee4b9706bd75408b470a596) | Go | JOSE |
| [golang-jwt/jwt](https://github.com/golang-jwt/jwt/tree/9a618efd06fc5036c19970cdbb1af8d0f802cc49) | Go | JWT |
| [golang/crypto](https://github.com/golang/crypto/tree/30a33513ff6dc70af58e35680e54167d239ce419) | Go | primitives protocols |
| [go-acme/lego](https://github.com/go-acme/lego/tree/54679098948d4bae957fafc02ea1ee4621bf1242) | Go | ACME TLS |
| [FiloSottile/age](https://github.com/FiloSottile/age/tree/b74dce4cdbe35b5e5f66c06d9612b72f89028758) | Go | file encryption |

### Batch 2

| Repository | Language | Intended context |
|---|---|---|
| [Legrandin/pycryptodome](https://github.com/Legrandin/pycryptodome/tree/93cf0e0a678ec2842381086048b43b070161d0a6) | Python | primitives |
| [pyca/pynacl](https://github.com/pyca/pynacl/tree/b9e7c8a0fcb2ade351c9860cfedf8f338955c48d) | Python | signatures encryption |
| [pyca/pyopenssl](https://github.com/pyca/pyopenssl/tree/1487da3773b0db3977353c9e379ad74124002c43) | Python | TLS bindings |
| [ronf/asyncssh](https://github.com/ronf/asyncssh/tree/0a98d32f3c63070036e2a5faf6b8a4b742c0d39e) | Python | SSH |
| [XML-Security/signxml](https://github.com/XML-Security/signxml/tree/ac6966c35cdd91d84febf02cf7761048e9b48a45) | Python | XML signatures |
| [getsops/sops](https://github.com/getsops/sops/tree/91eacd394a512ca4b3c999eef679be97bca95bce) | Go | secret encryption |
| [smallstep/crypto](https://github.com/smallstep/crypto/tree/516f3a2010a5c63c4e71357a3f813e0b9e84d090) | Go | keys certificates |
| [caddyserver/certmagic](https://github.com/caddyserver/certmagic/tree/cfd20205029dd9bd1166cdbd3e9708cba4d4db26) | Go | TLS automation |
| [caddyserver/caddy](https://github.com/caddyserver/caddy/tree/98b0bbd4774611c133463420d4cd047aa4622a51) | Go | TLS server |
| [hashicorp/vault](https://github.com/hashicorp/vault/tree/75b8e801d231a09f69547c0ad24011799c08a349) | Go | secrets platform |
| [hashicorp/consul](https://github.com/hashicorp/consul/tree/febfe8f7b7ea1bcee0f8947ac581f2b8e1ecda52) | Go | service security |

### Batch 3

| Repository | Language | Intended context |
|---|---|---|
| [django/django](https://github.com/django/django/tree/308b6d6ac0927d2095d380c84d9c7d101c851d4f) | Python | web signing |
| [jazzband/django-oauth-toolkit](https://github.com/jazzband/django-oauth-toolkit/tree/285ba9c38306bccf798cc4f9fe64fbbae8659e40) | Python | OAuth application |
| [psf/requests](https://github.com/psf/requests/tree/3c7baaa05ab4aa49cc819ce3a819d260de19c157) | Python | TLS consumer |
| [urllib3/urllib3](https://github.com/urllib3/urllib3/tree/c5347bbd39203d68d7b0e3ffb83ced3e3b4b9109) | Python | TLS transport |
| [encode/httpx](https://github.com/encode/httpx/tree/b5addb64f0161ff6bfe94c124ef76f6a1fba5254) | Python | TLS consumer |
| [aio-libs/aiohttp](https://github.com/aio-libs/aiohttp/tree/a2c6c92ccbe2e11735abea5fa1d901a09b5a3662) | Python | HTTP TLS |
| [tailscale/tailscale](https://github.com/tailscale/tailscale/tree/57ca6e1e2aeaa8794911c355c124c390e17dcd40) | Go | network identity |
| [WireGuard/wireguard-go](https://github.com/WireGuard/wireguard-go/tree/b3bc704ef0ee21a36298601a9e1e5ff90377ac52) | Go | VPN |
| [gliderlabs/ssh](https://github.com/gliderlabs/ssh/tree/909fa952d4e4cea072e860c61ecdd365764b4dce) | Go | SSH server |
| [pkg/sftp](https://github.com/pkg/sftp/tree/915d66ccbe3ec5fafa6250b466d45accff1b56e7) | Go | SSH consumer |
| [minio/minio](https://github.com/minio/minio/tree/7aac2a2c5b7c882e68c1ce017d8256be2feea27f) | Go | storage encryption |

### Batch 4

| Repository | Language | Intended context |
|---|---|---|
| [twisted/twisted](https://github.com/twisted/twisted/tree/ebfb002777b7676068f0b4cf1098f15c61b57483) | Python | network TLS |
| [tornadoweb/tornado](https://github.com/tornadoweb/tornado/tree/57deb98e96e13c5887ddde237c266fa4872ae46d) | Python | web TLS signing |
| [certbot/certbot](https://github.com/certbot/certbot/tree/138defe9c7c68ceb29a66cbd5f3a346567139211) | Python | ACME certificates |
| [mitmproxy/mitmproxy](https://github.com/mitmproxy/mitmproxy/tree/b08148b35d7679bc9be8d4a3d85b32bcea5ce250) | Python | TLS proxy |
| [element-hq/synapse](https://github.com/element-hq/synapse/tree/cc172f7ac79d71d995dc7180cfe2ebbe24538a12) | Python | messaging server |
| [etcd-io/etcd](https://github.com/etcd-io/etcd/tree/1573d59416efa220421c451f5266b24a5d8374ef) | Go | distributed TLS |
| [grpc/grpc-go](https://github.com/grpc/grpc-go/tree/bc90736a6fadc41582f9a23fb955bb66088f1bb8) | Go | RPC TLS |
| [ethereum/go-ethereum](https://github.com/ethereum/go-ethereum/tree/00821e33e43686a30c4ddcb49991307dc5a4db0e) | Go | signing protocols |
| [btcsuite/btcd](https://github.com/btcsuite/btcd/tree/dd169fe0c32a56087d28b92fff3b8cf4fb43477a) | Go | signing protocols |
| [golang/oauth2](https://github.com/golang/oauth2/tree/c624b89dadc3221560b7345c090bbe69e90808ee) | Go | OAuth consumer |
| [coreos/go-oidc](https://github.com/coreos/go-oidc/tree/c914bd380327a5a3a81403774d1a5d5b73772ce7) | Go | OIDC verification |
