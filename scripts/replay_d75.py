"""Replay frozen source-only inputs; fail on silent baseline drift."""
import json, csv, os, subprocess, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from compare_d41 import read, sites, save
from compare_d50 import guard

study=Path('docs/research/study44')
version='80' if '--80' in sys.argv else '75'
base=Path(f'runtime/d{version}-replay')
def run(item):
    group,name=item
    old=Path('runtime/d70s-'+group)/name
    out=base/group/name
    out.mkdir(parents=True,exist_ok=True)
    if group=='extra':
        src=Path('runtime/d70-input')/name/'repository'
        pin=src.parent/'meta.json'
    elif group=='batch':
        src=Path('runtime/d41-batch')/name/'source'
        pin=old/'pin.json'
    else:
        src=Path('runtime/d41-input')/name/'repository'
        if name=='paramiko__paramiko':
            src=Path('../study44-workspace/repos')/name
        pin=old/'pin.json'
    env=dict(os.environ,PRIVATE_ONLY="true",PQMIGRATE_CACHE_DIR=str(out.resolve()))
    env.pop("PQMIGRATE_CBOM_FILE",None)
    with (out/'scan.log').open('w') as log:
        proc=subprocess.run([sys.executable,'-X','utf8','runtime/d70s-engine/worker/scan_runner.py',str(src),str(out),str(pin)],env=env,stdout=log,stderr=log,timeout=3600)
    if proc.returncode:
        if (old/'report.json').exists() or '2 MB' not in (out/'scan.log').read_text('utf8'):
            raise RuntimeError(name)
        status='blocked_size_limit'
        b={}
    else:
        x,y=[read(d/'provenance.json') for d in (old,out)]
        if any(x.get(k)!=y.get(k) for k in ('source_files','source_commit','analyzer_tree_sha256')):
            raise ValueError(name+' manifest drift')
        before,after=[read(d/'report.json') for d in (old,out)]
        a,b=sites(before),sites(after)
        guard(a,b)
        if a.keys()!=b.keys() or any(a[k]['role']!=b[k]['role'] for k in b) or before['errors']!=after['errors']:
            raise ValueError(name+' result drift')
        status='partial' if after['errors'] else 'matched'
    print(group,name,status,flush=True)
    return dict(group=group,repository=name,status=status,sites=len(b),answered=sum(x['role']!='unknown' for x in b.values()))

if __name__=='__main__':
    jobs=[(r['group'],r['repository']) for r in csv.DictReader((study/'D70s_REPLAY.csv').open())]
    jobs+=[('extra',r['repository']) for r in csv.DictReader((study/'D70s_EXTRA.csv').open())]
    if len(set(jobs))!=57: raise ValueError('scope drift')
    jobs.sort(key=lambda pair:-(Path('runtime/d70s-'+pair[0])/pair[1]).stat().st_size)
    with ThreadPoolExecutor(2) as pool:
        save(study/f'D{version}_REPLAY.csv',list(pool.map(run,jobs)))
