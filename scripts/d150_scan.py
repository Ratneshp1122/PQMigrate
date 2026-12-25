"""Run the D110 cohort with the same input scope in fresh, network-isolated workers."""
import csv, json, os, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from d110 import ROOT, BASE, STUDY, manifest, work
from d110_results import digest, read, sites, save

RUN=ROOT/'runtime/d150-final'
ENGINE=RUN/'engine'


def prepare():
    ENGINE.mkdir(parents=True,exist_ok=True)
    for d in ('scanner','resolver','mapper','report','risk','schema','exporters','knowledge','worker'):
        shutil.copytree(ROOT/d,ENGINE/d,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__'))
    (ENGINE/'scripts').mkdir(exist_ok=True)
    for path in ('__init__.py','scripts/d110.py'):
        shutil.copyfile(ROOT/path,ENGINE/path)


def scan(row):
    src=work(row)/(row['commit']+'.tgz')
    dest=RUN/row['repository'].replace('/','__')
    dest.mkdir(exist_ok=True)
    if digest(src)!=row['archive']: raise ValueError('archive mismatch')
    if (dest/'ok').exists():return
    name='pq150-'+row['commit'][:12]
    cmd=['docker','run','--rm','--name',name,'--network','none','--read-only','--cap-drop=ALL',
       '--security-opt=no-new-privileges','--pids-limit','64','--memory','1650m','--cpus','2','--user','65534:65534',
       '--tmpfs','/tmp:rw,noexec,nosuid,nodev,size=950m,mode=1777','-e','PRIVATE_ONLY=true','-e','PQMIGRATE_CACHE_DIR=/tmp',
       '-v',str(src)+':/archive.tgz:ro','-v',str(dest)+':/out','-v',str(ENGINE)+':/engine:ro',
       '--entrypoint','python','pqmigrate-d41-worker:latest','-IB','/engine/scripts/d110.py','inside',
       row['repository'],row['commit'],row['scope']]
    with (dest/'run.log').open('w') as log:
        try:
            code=subprocess.run(cmd,stdout=log,stderr=log,timeout=900).returncode
        except subprocess.TimeoutExpired:
            subprocess.run(['docker','kill',name],capture_output=True,timeout=20)
            code=124
    (dest/'exit').write_text(str(code))
    if not code:(dest/'ok').touch()
    print(row['repository'],code,flush=True)


def rows():
    with (STUDY/'D106_RESULTS.csv').open() as f:
        data=list(csv.DictReader(f))
    assert len(data)==54 and {r['repository']:r['commit'] for r in data}=={r['repository']:r['commit'] for r in manifest()}
    return data

if __name__=='__main__':
    prepare()
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(scan,rows()))
