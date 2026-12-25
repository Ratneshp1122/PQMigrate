"""Local pilot controls. Only observe existing application connections."""
import hashlib,hmac,json,re,ssl,sqlite3,subprocess,time,secrets
from pathlib import Path
from .cloud_metadata import metadata
from .tls_inventory import certificate_id

def observe_tls(service,sock):
    if not re.fullmatch('[a-z0-9-]{1,64}',service) or not sock.version() or not sock.cipher():
        raise ValueError('expected registered alias and negotiated TLS')
    der=sock.getpeercert(binary_form=True)
    return dict(service=service,protocol=sock.version(),cipher=sock.cipher()[0],
        certificate=certificate_id(ssl.DER_cert_to_PEM_cert(der)) if der else None,
        negotiated_group=None)

def certificates(pem,observations):
    if len(pem)>2_000_000 or 'PRIVATE KEY' in pem:raise ValueError('public input only')
    chain=re.findall(r'-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----',pem,re.S)
    if not chain or len(chain)>32:raise ValueError('invalid certificate bundle')
    return {cid:sorted({o['service'] for o in observations if o['certificate']==cid})
            for cid in map(certificate_id,chain)}

def key_inventory(path,bindings):
    """Join a sanitized KMS export on opaque asset references. No provider connections."""
    result=[]
    for item in metadata(path):
        owners=sorted(set(bindings.get(item['source'],[])))
        result.append(dict(**item,services=owners,confirmed=False))
    return result

def private_revision(root,alias,sha):
    """Only pre-provisioned, local bare mirrors. No credential handling or network fetch."""
    if not re.fullmatch('[a-zA-Z0-9_-]{1,70}',alias) or not re.fullmatch('[a-f0-9]{40}',sha):
        raise ValueError('invalid mirror or SHA')
    root=Path(root).resolve(strict=True)
    repo=root/(alias+'.git')
    if repo.is_symlink() or repo.resolve(strict=True).parent!=root:raise ValueError('untrusted mirror')
    def git(*args):
        return subprocess.check_output(['git','--no-replace-objects','--git-dir='+str(repo),*args],
            timeout=10,stderr=subprocess.DEVNULL,text=True).strip()
    if git('rev-parse','--is-bare-repository')!='true' or git('cat-file','-t',sha)!='commit':
        raise ValueError('commit missing')
    return repo,sha

class TenantStore:
    """Scoped pilot job store. Use verified server-side principal, never request claims."""
    def __init__(self,connection):
        self.db=connection
        self.db.execute("""CREATE TABLE IF NOT EXISTS pilot_jobs(
          tenant TEXT, id TEXT, state TEXT, lease TEXT, until_s INTEGER, result TEXT,
          PRIMARY KEY(tenant,id))""")

    def submit(self,tenant,job):
        if not tenant or not job:raise ValueError('scope')
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO pilot_jobs VALUES(?,?,'queued',NULL,0,NULL)",(tenant,job))

    def status(self,tenant,job):
        return self.db.execute('SELECT state,result FROM pilot_jobs WHERE tenant=? AND id=?',(tenant,job)).fetchone()

    def request(self,credentials,bearer,tenant,action,job):
        actor=authorize(credentials,bearer,tenant,action)
        if action=='submit':self.submit(actor['tenant'],job)
        return self.status(actor['tenant'],job)

def authorize(registry,bearer,tenant,action):
    """Operator-provisioned random service credentials. Store digests only."""
    if not isinstance(bearer,str) or len(bearer)<43:raise PermissionError()
    digest=hashlib.sha256(bearer.encode()).hexdigest()
    matches=[a for a in registry if hmac.compare_digest(a['sha256'],digest)]
    allowed={'reader':['status'],'operator':['status','submit']}
    if len(matches)!=1:raise PermissionError()
    a=matches[0]
    if (a['tenant']!=tenant or a.get('revoked') is not False or not time.time()<a['expires']
        or action not in allowed.get(a['role'],[])):raise PermissionError()
    return a

def claim(store,tenant,ttl=60):
    if not tenant or not 1<=ttl<=3600:raise ValueError('invalid lease')
    token=secrets.token_hex(32)
    with store.db:
        job=store.db.execute("""UPDATE pilot_jobs SET lease=?,until_s=unixepoch()+?,state='active'
           WHERE tenant=? AND id=(SELECT id FROM pilot_jobs WHERE tenant=? AND state!='done'
           AND until_s<=unixepoch() ORDER BY id LIMIT 1) RETURNING id""",
           (token,ttl,tenant,tenant)).fetchone()
    return (job[0],token) if job else None

def finish(store,tenant,job,token,result):
    with store.db:
        count=store.db.execute("""UPDATE pilot_jobs SET result=?,state='done',lease=NULL
            WHERE tenant=? AND id=? AND state='active' AND lease=? AND until_s>unixepoch()""",
            (result,tenant,job,token)).rowcount
        if count!=1:raise PermissionError('stale lease')
