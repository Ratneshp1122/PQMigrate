import csv,json,subprocess,concurrent.futures,datetime
from pathlib import Path
B=Path(__file__).parent
batches=[
[('jpadilla/pyjwt','Python','JWT'),('paramiko/paramiko','Python','SSH'),('pyca/cryptography','Python','primitives'),('authlib/authlib','Python','OAuth JOSE'),('mpdavis/python-jose','Python','JOSE'),('latchset/jwcrypto','Python','JOSE'),('go-jose/go-jose','Go','JOSE'),('golang-jwt/jwt','Go','JWT'),('golang/crypto','Go','primitives protocols'),('go-acme/lego','Go','ACME TLS'),('FiloSottile/age','Go','file encryption')],
[('Legrandin/pycryptodome','Python','primitives'),('pyca/pynacl','Python','signatures encryption'),('pyca/pyopenssl','Python','TLS bindings'),('ronf/asyncssh','Python','SSH'),('XML-Security/signxml','Python','XML signatures'),('getsops/sops','Go','secret encryption'),('smallstep/crypto','Go','keys certificates'),('caddyserver/certmagic','Go','TLS automation'),('caddyserver/caddy','Go','TLS server'),('hashicorp/vault','Go','secrets platform'),('hashicorp/consul','Go','service security')],
[('django/django','Python','web signing'),('jazzband/django-oauth-toolkit','Python','OAuth application'),('psf/requests','Python','TLS consumer'),('urllib3/urllib3','Python','TLS transport'),('encode/httpx','Python','TLS consumer'),('aio-libs/aiohttp','Python','HTTP TLS'),('tailscale/tailscale','Go','network identity'),('WireGuard/wireguard-go','Go','VPN'),('gliderlabs/ssh','Go','SSH server'),('pkg/sftp','Go','SSH consumer'),('minio/minio','Go','storage encryption')],
[('twisted/twisted','Python','network TLS'),('tornadoweb/tornado','Python','web TLS signing'),('certbot/certbot','Python','ACME certificates'),('mitmproxy/mitmproxy','Python','TLS proxy'),('element-hq/synapse','Python','messaging server'),('etcd-io/etcd','Go','distributed TLS'),('grpc/grpc-go','Go','RPC TLS'),('ethereum/go-ethereum','Go','signing protocols'),('btcsuite/btcd','Go','signing protocols'),('golang/oauth2','Go','OAuth consumer'),('coreos/go-oidc','Go','OIDC verification')]]
exposed={'jpadilla/pyjwt','paramiko/paramiko','pyca/cryptography','go-jose/go-jose','golang-jwt/jwt','golang/crypto'}
def check(item):
 batch,repo,language,domain=item
 url='https://github.com/'+repo+'.git'
 row={'batch':batch,'repository':repo,'url':url,'language':language,'domain':domain,'previously_exposed':repo in exposed,'study_role':'development','selection_status':'candidate','pinned_commit':'','scan_status':'not_run','license_status':'pending_checkout_review'}
 try:
  r=subprocess.run(['git','-c','credential.helper=','ls-remote',url,'HEAD'],capture_output=True,text=True,timeout=60)
  if r.returncode==0 and r.stdout.strip():row.update(selection_status='remote_verified',pinned_commit=r.stdout.split()[0])
  else:row.update(selection_status='verification_failed',error=r.stderr[-500:])
 except Exception as e:row.update(selection_status='verification_failed',error=str(e))
 return row
if __name__=='__main__':
 items=[(i+1,*x) for i,b in enumerate(batches) for x in b]
 assert len(items)==44 and len({x[1] for x in items})==44
 with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:rows=list(pool.map(check,items))
 manifest={'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'selection':'purposive Python/Go development repositories, not random sample or held-out evaluation','repositories':rows}
 path=B/'repositories.lock.json'
 with path.open('x',encoding='utf8') as f:json.dump(manifest,f,indent=2)
 with (B/'repositories.csv').open('x',newline='',encoding='utf8') as f:
  fields=[k for k in rows[0] if k!='error'];w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(rows)
 print(json.dumps({'repositories':len(rows),'verified':sum(x['selection_status']=='remote_verified' for x in rows),'failed':[x for x in rows if x['selection_status']!='remote_verified']},indent=2))
