import json,csv,hashlib,datetime,concurrent.futures
from pathlib import Path
from prepare_manifest import check
B=Path(__file__).parent
batches=[
[('jpadilla/pyjwt','Python','JWT'),('paramiko/paramiko','Python','SSH'),('pyca/cryptography','Python','primitives'),('go-jose/go-jose','Go','JOSE'),('golang-jwt/jwt','Go','JWT'),('bcgit/bc-java','Java','primitives'),('jwtk/jjwt','Java','JWT'),('panva/jose','JavaScript/TypeScript','JOSE'),('auth0/node-jsonwebtoken','JavaScript/TypeScript','JWT'),('rustls/rustls','Rust','TLS'),('briansmith/ring','Rust','primitives')],
[('authlib/authlib','Python','OAuth JOSE'),('Legrandin/pycryptodome','Python','primitives'),('golang/crypto','Go','primitives protocols'),('FiloSottile/age','Go','file encryption'),('getsops/sops','Go','secret encryption'),('spring-projects/spring-security','Java','application security'),('keycloak/keycloak','Java','identity platform'),('digitalbazaar/forge','JavaScript/TypeScript','primitives certificates'),('brix/crypto-js','JavaScript/TypeScript','symmetric hash'),('dalek-cryptography/curve25519-dalek','Rust','curve primitives'),('RustCrypto/signatures','Rust','signature primitives')],
[('django/django','Python','web signing'),('urllib3/urllib3','Python','TLS transport'),('ronf/asyncssh','Python','SSH'),('tailscale/tailscale','Go','network identity'),('hashicorp/vault','Go','secrets platform'),('apache/mina-sshd','Java','SSH'),('apache/httpcomponents-client','Java','TLS consumer'),('paulmillr/noble-curves','JavaScript/TypeScript','curve primitives'),('paulmillr/noble-hashes','JavaScript/TypeScript','hash KDF'),('RustCrypto/hashes','Rust','hash primitives'),('RustCrypto/AEADs','Rust','authenticated encryption')],
[('psf/requests','Python','TLS consumer'),('certbot/certbot','Python','ACME certificates'),('go-acme/lego','Go','ACME TLS'),('grpc/grpc-go','Go','RPC TLS'),('coreos/go-oidc','Go','OIDC verification'),('tink-crypto/tink-java','Java','crypto abstraction'),('auth0/java-jwt','Java','JWT'),('openpgpjs/openpgpjs','JavaScript/TypeScript','OpenPGP'),('nodejs/undici','JavaScript/TypeScript','TLS consumer'),('sfackler/rust-openssl','Rust','OpenSSL bindings'),('seanmonstar/reqwest','Rust','TLS consumer')]]
if __name__=='__main__':
 old=json.loads((B/'versions/v1/repositories.lock.json').read_text());previous={x['repository']:x for x in old['repositories']}
 items=[(i+1,*x) for i,b in enumerate(batches) for x in b]
 with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:rows=list(pool.map(check,items))
 assert len(rows)==len({r['repository'] for r in rows})==44
 failed=[r for r in rows if r['selection_status']!='remote_verified']
 if failed:print(json.dumps(failed,indent=2));raise SystemExit(1)
 for r in rows:
  r['remote_head_at_v2_verification']=r['pinned_commit']
  if r['repository'] in previous:r['pinned_commit']=previous[r['repository']]['pinned_commit'];r['pin_origin']='retained_v1'
  else:r['pin_origin']='new_v2'
  r['pqmigrate_native_semantic_status']='bounded_existing_support' if r['language'] in ['Python','Go'] else 'not_implemented'
 out={'version':2,'supersedes':'versions/v1/repositories.lock.json','created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'selection':'purposive multilingual development corpus; not held-out; intended analysis language is not exhaustive repository language inventory','repositories':rows}
 V=B/'versions/v2';V.mkdir(parents=True,exist_ok=False)
 (V/'repositories.lock.json').write_text(json.dumps(out,indent=2))
 with (V/'repositories.csv').open('w',newline='',encoding='utf8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 (V/'repositories.lock.sha256').write_text(hashlib.sha256((V/'repositories.lock.json').read_bytes()).hexdigest()+'  repositories.lock.json\n')
 print('Verified and pinned 44 multilingual repositories. Version 2 staged.')
