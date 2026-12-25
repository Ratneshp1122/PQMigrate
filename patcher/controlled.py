"""Fixture-only changes. The source of a scanned repository is never executed."""
import ast,difflib,hashlib,json,subprocess,sys,tempfile,time,shutil
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'lab100'
REGISTRY={'detached-v1':('RSA','signature','ML-DSA-65'),
          'standalone-v1':('ECDH','key_establishment','ML-KEM-768')}

def select(rule,primitive,role):
    entry=REGISTRY.get(rule)
    if not entry or entry[:2]!=(primitive,role):raise ValueError('unsupported playbook')
    return entry[2]

def digest(content):
    return hashlib.sha256(content.encode()).hexdigest()

def transform(src,expected):
    original=(LAB/'fixture.py').read_text()
    if digest(src)!=expected or src!=original:raise ValueError('unapproved source')
    module=ast.parse(src)
    node,=[n.value for n in module.body if isinstance(n,ast.Assign) and
           isinstance(n.targets[0],ast.Name) and n.targets[0].id=='PROVIDER']
    if ast.literal_eval(node)!='RSA':raise ValueError('stale provider')
    lines=src.splitlines(keepends=True)
    value=select('detached-v1','RSA','signature')
    i=node.lineno-1
    lines[i]=lines[i][:node.col_offset]+json.dumps(value)+lines[i][node.end_col_offset:]
    patched=''.join(lines)
    compile(patched,'fixture.py','exec')
    return patched

def validate_signature():
    """Exercise positive and wrong message/key checks in the packaged fixture."""
    src=(LAB/'fixture.py').read_text()
    for code,expected in [(src,'RSA'),(transform(src,digest(src)),'ML-DSA-65')]:
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'fixture.py'
            path.write_text(code)
            result=subprocess.check_output([sys.executable,'-I',str(path)],timeout=30).decode().strip()
            if result!=expected:raise ValueError('signature validation')
    return expected

def validate_kem():
    """Standalone functional check. No wire protocol or customer key material."""
    import hmac
    from pqcrypto.kem import ml_kem_768 as kem
    public,secret=kem.keygen()
    ciphertext,sender=kem.encaps(public)
    receiver=kem.decaps(secret,ciphertext)
    if not hmac.compare_digest(sender,receiver):raise ValueError('key agreement failed')
    return dict(algorithm=select('standalone-v1','ECDH','key_establishment'),
                ciphertext_bytes=len(ciphertext),shared_bytes=len(receiver))

def proposal():
    src=(LAB/'fixture.py').read_text()
    patched=transform(src,digest(src))
    deps=(LAB/'rsa.txt').read_text()
    files={'fixture.py':(src,patched),'requirements.txt':(deps,deps+'pqcrypto==1.0.0\n')}
    diff=''.join(''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),'a/'+name,'b/'+name))
                 for name,(a,b) in files.items())
    return files,diff,dict(title='Review detached ML-DSA-65 laboratory adapter',base=digest(src),
                patch_sha256=digest(diff),state='local_draft',source_write=False)

def container_cmd(wheels):
    return ['docker','run','--rm','--network','none','--read-only','--user','65534:65534',
        '--cap-drop=ALL','--security-opt=no-new-privileges','--memory','512m','--cpus','1','--pids-limit','48',
        '--tmpfs','/tmp:rw,exec,nosuid,nodev,size=220m,mode=1777','-v',str(wheels.resolve())+':/wheels:ro',
        '-v',str(LAB)+':/review/lab100:ro','-v',str(ROOT/'patcher')+':/review/patcher:ro',
        '-w','/review','python:3.12-bookworm','sh','-ec',
        """python -m venv /tmp/v
/tmp/v/bin/python -m pip install --no-cache-dir --no-index --find-links=/wheels cryptography==51.0.1 pqcrypto==1.0.0 >/dev/null
/tmp/v/bin/python -B -c 'from patcher.controlled import *;print(json.dumps(dict(signature=validate_signature(),kem=validate_kem())))'"""]

def provider_checks():
    from lab100.validate import interop
    with tempfile.TemporaryDirectory() as d:
        evidence=interop(Path(d))
    return validate_sizes(evidence)

def validate_sizes(evidence):
    if (evidence['signature_bytes'],evidence['ciphertext_bytes'],evidence['shared_bytes'])!=(3309,1088,32):
        raise ValueError('adapter output mismatch')
    return evidence

def regression(old,new,ratio=1.5):
    if not old or old.keys()!=new.keys() or ratio<1:raise ValueError('incomparable samples')
    from math import isfinite
    results={}
    for k in old:
        a,b=old[k]['median_us'],new[k]['median_us']
        if not all(isfinite(x) and x>0 for x in [a,b]):raise ValueError('invalid timing')
        results[k]=dict(ratio=round(b/a,3),review=b/a>ratio)
    return results

def rollback(diff):
    files,original,record=proposal()
    if digest(diff)!=record['patch_sha256']:raise ValueError('patch changed')
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        for name,(a,b) in files.items():(root/name).write_text(a,encoding='utf8',newline='')
        for side,flags in [(1,[]),(0,['--reverse'])]:
            for mode in [['--check'],[]]:
                subprocess.run(['git','-c','core.autocrlf=false','apply',*flags,*mode,'-'],cwd=td,input=diff.encode(),check=True,timeout=15)
            for name,pair in files.items():
                if (root/name).read_bytes()!=pair[side].encode():raise ValueError('byte mismatch')
    return True

def rehearsal(container):
    from lab100.validate import measure
    files,diff,record=proposal()
    if container!=dict(signature=validate_signature(),kem=validate_kem()):
        raise ValueError('container mismatch')
    interop=provider_checks()
    a,b=measure(),measure()
    ratios=regression(a['operations'],b['operations'])
    return dict(draft=record,rollback=rollback(diff),interop=interop,container=container,
        samples=a['samples'],first=a['operations'],second=b['operations'],performance=ratios,
        approval='pending',production_authorized=False)
