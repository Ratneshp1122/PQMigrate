"""Source-only fallback when Docker cannot start. No repository builds or imports."""
import json, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from d110 import manifest, unpack, work, BASE, ROOT


def run(r, replay=False):
    folder=work(r)
    series='local-replay' if replay else 'native'
    if (not replay and (folder/'baseline/success').exists()) or (folder/series/'success').exists():
        return
    archive=folder/(r['commit']+'.tgz')
    out=folder/series
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BASE) as d, (folder/(series+'.log')).open('w') as log:
        tmp=Path(d)
        source=tmp/'input'
        source.mkdir()
        try:
            skipped=unpack(archive,source,r['commit'])
            (out/'skips.json').write_text(json.dumps(skipped))
            meta=tmp/'meta.json'
            meta.write_text(json.dumps(dict(repository_url='https://github.com/'+r['repository']+'.git',source_commit=r['commit'],requested_ref=r['commit'])))
            env={k:os.environ[k] for k in ('SystemRoot','PATH','WINDIR') if k in os.environ}
            env.update(PRIVATE_ONLY='true',PQMIGRATE_CACHE_DIR=d,TEMP=d,TMP=d)
            status=subprocess.run([sys.executable,'-IB','-X','utf8',str((ROOT if replay else BASE/'engine')/'worker/scan_runner.py'),str(source),str(out),str(meta)],
                cwd=BASE/'engine',env=env,stdout=log,stderr=log,timeout=600).returncode
        except subprocess.TimeoutExpired:
            status=124
        except (ValueError,OSError) as exc:
            print(type(exc).__name__,str(exc)[:150],file=log)
            status=1
    (folder/(series+'.exit')).write_text(str(status))
    if status==0:
        (out/'success').touch()
    print(r['repository'],status,flush=True)


if __name__=='__main__':
    with ThreadPoolExecutor(3) as pool:
        rows=manifest()
        if sys.argv[1:]:
            list(pool.map(lambda r: run(r,True),[r for r in rows if r['repository'] in sys.argv[1:]]))
        else:
            list(pool.map(run,rows))
