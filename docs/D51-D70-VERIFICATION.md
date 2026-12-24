# D51-D70 engineering and reproduction notes

## Reading the live dashboard

Open http://127.0.0.1:5174/scans and choose **HashiCorp Vault (D70 pinned)**. Old entries retain their original reports. The workspace overview combines saved scans, including repeats. The detail page shows the scan number, source revision and analyzer hash. Use the per-scan figure when comparing to the benchmark.

The numerator counts known roles on linked, non-configuration operations. The denominator includes both known and unknown roles on those operations. Imports, candidates, setup and lexical leads never enter it. "Findings" includes several of these categories and is a different quantity. Finding counts and role coverage cannot establish recall, accuracy or security.

The old local record #24 contained four linked answers out of four eligible operations, 422 total findings and one analysis error. That is the nearest stored result to the reported "4 / 600". The exact screen the user recalled was not available. The old worker used engine ca87936ef50b and analysed 2,664 files. The new benchmark uses the same Vault revision 1dbd3f21bceca24be1b451bdc071e2d8711686a3 and inspects 4,993 files. The CLI results were previously outside the dashboard database.

## Scope by milestone

| Day | Implemented | Boundary |
|---|---|---|
| D51 | Historical coverage correction, exposed-case review, repeatable error listing | Original labels retained. HS256 verification is classified as MAC. Serial-number inspection remains disputed. |
| D52 | Bounded JCA wildcard imports with ambiguity checks | No compiler classpath or full overload/inheritance resolution |
| D53 | Local Java key accessor aliases into JCA initializers | Limited to tracked declarations. Branches, reassignment and escape can prevent resolution. |
| D54 | Typed Go certificate helper evidence | Single argument, same file. Does not model arbitrary interfaces or SSA. |
| D55 | Python function-to-site and possible caller edges | Direct calls to top-level unshadowed functions. Call edges cannot prove a role. |
| D56 | Node digest state, browser Web Crypto aliases, constant option objects | Syntactic local use, no general async analysis |
| D57 | Rust typed signing keys and digest state | No macro expansion, build flags or general trait solving |
| D58 | Versioned operation view and consistent eligibility count | No guessed key origin or provider |
| D59 | Site language/confidence and explicit cross-file dependencies | Optional pqmigrate-links.json contains pairs of in-snapshot relative paths. A declared link does not prove execution. |
| D60 | Frozen 20-scope paired replay and known-answer gate | D42 fixed-site and Vault coverage targets missed |
| D61 | C and C++ lexical discovery | Selected library calls only |
| D62 | C# lexical discovery | Selected .NET APIs only |
| D63 | Kotlin lexical discovery | Selected JCA and Android APIs |
| D64 | Swift, PHP, Dart, Ruby inventory | All eight added languages are lexical only. Matches can include declarations or inactive code. |
| D65 | Poetry, Composer, Yarn, Gemfile locks, Gradle and .csproj package references | No builds or package installation. Transitive depth varies by format. |
| D66 | Framework candidate edges | Configuration hints only. No conclusion about runtime crypto. |
| D67 | Apache, HAProxy and Ingress evidence alongside Nginx | Local references only. No network probing or private-key collection. |
| D68 | Offline metadata adapters for six providers | No live cloud access. Supply a local sanitized list via PQMIGRATE_KEY_METADATA or an owner-scoped catalog keyMetadataFile. |
| D69 | CBOM language, site, source hash, eligibility and selected relationships | Supplemental properties in CycloneDX 1.7. Interoperability with other vendors remains unevaluated. |
| D70 | Expanded study and 512 parametrized lexical checks | Generated syntax variations, not 512 independently designed cases |

The D68 list accepts only provider, identifier and type fields. Field pairs are aws KeyId/KeySpec, azure kid/kty, gcp name/algorithm, vault name/type, hsm label/key_type and kubernetes name/type. Use non-sensitive identifiers. The output hashes identifiers and preserves the algorithm label. Never submit credentials or private material.

## Verification

From pqmigrate-push-stage in PowerShell, with the pinned snapshots retained under runtime, verify the existing replays. The tests do not need customer repositories.

~~~powershell
$env:PYTHONUTF8='1'
$py='.\.venv-live\Scripts\python.exe'
& $py -m pytest -q -p no:cacheprovider
& $py scripts/gate_d70.py 60
& $py scripts/gate_d70.py 70
& $py scripts/verify_d70.py
Push-Location backend
mvn.cmd test
Pop-Location
Push-Location frontend
npm.cmd run build
Pop-Location
~~~

scripts/replay_phase.py 60 and 70 create fresh engine directories. They intentionally refuse to replace existing runs. Use separate clean output workspaces with the D41 inputs, D50 reports and sibling Paramiko checkout. The original saved engine folders are required to recreate the historical checkpoints exactly. The acquisition helper downloads default heads and records their hashes. For replication retain the original checkouts, since default heads can change. scripts/d70_extra.py replays the supplemental pins. A separate script records the three restricted source subtrees without overwriting failures.

The local Docker override depends on runtime/d70-engine, runtime/d70-targets.json, the saved Vault checkout, the built jar, frontend/dist, the review environment file and the local worker base image. It mounts the D70 scanner over the pre-existing Python runtime. Keep these inputs local. To restart the same stack use the following command from the repository root.

~~~powershell
docker compose --env-file runtime/compose-review.env -p pqmigrate-review -f deployment/compose.yaml -f deployment/compose.d70.yaml up -d --no-build
~~~

Do not use the base compose file alone for this pinned demonstration. scripts/check_vault_d70.py reads the existing local review account, reuses the scan ID in runtime/d70-scan.txt and checks the API. Without that marker it submits a new job. It is specific to this local environment.

