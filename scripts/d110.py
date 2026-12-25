"""Pinned source-only evaluation. Run from repository root with Python 3.12."""
import csv, hashlib, json, re, shutil, subprocess, sys, tarfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath, PureWindowsPath

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / 'docs/research/study44'
BASE = ROOT / 'runtime/d110'
SECTORS = ['cryptography','banking-payments','certificates']


def manifest():
    with (STUDY/'D101_CANDIDATES.csv').open(encoding='utf8') as f:
        rows = list(csv.DictReader(f))
    assert len({r['repository'].lower() for r in rows}) == len(rows) == 54
    assert all(sum(r['sector']==g for r in rows)==18 for g in SECTORS)
    for r in rows:
        assert re.fullmatch(r'[\w.-]+/[\w.-]+', r['repository'])
        assert re.fullmatch('[a-f0-9]{40}', r['commit'])
    return rows


def unpack(path, destination, sha, scoped=False):
    total = 0
    skipped = []
    with tarfile.open(path,'r|gz') as archive:
        for i,m in enumerate(archive):
            parts = PurePosixPath(m.name).parts
            if not parts or not parts[0].endswith('-'+sha) or '..' in parts or '\\' in m.name or any(':' in part or part.endswith((' ','.')) or PureWindowsPath(part).is_reserved() for part in parts):
                raise ValueError('invalid archive path or revision')
            if not m.isfile() or len(parts)<2:
                continue
            if Path(m.name).suffix not in {'.go','.java','.py','.js','.mjs','.ts','.tsx','.cjs','.rs','.kt','.c','.cpp','.h','.cs','.rb','.php','.json','.xml','.toml','.mod','.sum','.lock','.txt','.yaml','.yml','.gradle','.kts','.jsx','.pem','.cfg','.ini','.properties','.swift','.dart','.cc','.cxx','.hpp','.csproj','.conf','.crt','.md','.sh'} and Path(m.name).name not in {'build.gradle','Gemfile.lock'}:
                continue
            if scoped:
                if not m.name.endswith('.go'):
                    skipped.append(m.name)
                    continue
                with archive.extractfile(m) as src:
                    data = src.read(2_000_001)
                if len(data)>2_000_000 or b'Code generated' in data[:3000] or b'DO NOT EDIT' in data[:3000]:
                    skipped.append(m.name)
                    continue
                dest = destination.joinpath(*parts[1:])
                dest.parent.mkdir(parents=True,exist_ok=True)
                with dest.open('xb') as out:
                    out.write(data)
                total += len(data)
                if total>100_000_000:
                    raise ValueError('retry exceeds budget')
                continue
            if m.size>2_000_000:
                skipped.append(m.name)
                continue
            total += m.size
            if total > 450_000_000 or i > 250000:
                raise ValueError('archive budget exceeded')
            dest = destination.joinpath(*parts[1:])
            dest.parent.mkdir(parents=True, exist_ok=True)
            with archive.extractfile(m) as src, dest.open('xb') as out:
                shutil.copyfileobj(src,out)
    return skipped


def work(r):
    return BASE/r['repository'].replace('/','__')


def fetch(r):
    folder = work(r)
    folder.mkdir(parents=True,exist_ok=True)
    archive = folder/(r['commit']+'.tgz')
    if not archive.exists():
        url = 'https://codeload.github.com/'+r['repository']+'/tar.gz/'+r['commit']
        tmp = archive.with_suffix('.part')
        result = subprocess.run(['curl','-fsSL','--proto','=https','--retry','2','--max-time','240','--max-filesize','350000000','-o',str(tmp),url])
        if result.returncode:
            print('download failed',r['repository'],flush=True)
            return
        tmp.replace(archive)
    print('downloaded',r['repository'],archive.stat().st_size,flush=True)


def inside(repo,sha,series='baseline'):
    source = Path('/tmp/input')
    source.mkdir()
    skipped = unpack('/archive.tgz',source,sha,series=='scoped')
    Path('/out/skips.json').write_text(json.dumps(skipped))
    Path('/tmp/meta.json').write_text(json.dumps(dict(repository_url='https://github.com/'+repo+'.git',source_commit=sha,requested_ref=sha)))
    subprocess.run([sys.executable,'-B','/engine/worker/scan_runner.py',str(source),'/out','/tmp/meta.json'],check=True)


def scan(r, series):
    if series not in {'baseline','scoped','replay'}:
        raise ValueError('invalid scan series')
    folder = work(r)
    out = folder/series
    out.mkdir(parents=True,exist_ok=True)
    archive = folder/(r['commit']+'.tgz')
    if not archive.exists():
        return
    if (out/'success').exists():
        return
    name = 'd110-'+r['commit'][:12]
    cmd = ['docker','run','--name',name,'--rm','--network','none','--read-only','--user','65534:65534',
           '--cap-drop=ALL','--security-opt=no-new-privileges','--pids-limit','64','--memory','2100m','--cpus','3',
           '--tmpfs','/tmp:rw,nosuid,nodev,noexec,size=1100m,mode=1777','-e','PRIVATE_ONLY=true','-e','PQMIGRATE_CACHE_DIR=/tmp',
           '-v',str(archive)+':/archive.tgz:ro','-v',str(out)+':/out','-v',str(BASE/'engine')+':/engine:ro',
           '--entrypoint','python','pqmigrate-d41-worker:latest','-IB','/engine/scripts/d110.py','inside',r['repository'],r['commit'],series]
    with (folder/(series+'.log')).open('w') as log:
        try:
            status = subprocess.run(cmd,stdout=log,stderr=log,timeout=600).returncode
        except subprocess.TimeoutExpired:
            subprocess.run(['docker','kill',name],capture_output=True)
            status = 124
    (folder/(series+'.exit')).write_text(str(status))
    if status==0:
        (out/'success').touch()
    print(series,r['repository'],status,flush=True)


if __name__=='__main__':
    action,*args=sys.argv[1:]
    if action=='inside':
        inside(*args)
    elif action=='prepare':
        source = Path(args[0]).resolve() if args else ROOT
        engine = BASE/'engine'
        engine.mkdir(parents=True,exist_ok=True)
        for d in ['worker','scanner','resolver','mapper','report','risk','schema','exporters','knowledge']:
            shutil.copytree(source/d,engine/d,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__'))
        (engine/'scripts').mkdir(exist_ok=True)
        shutil.copyfile(source/'__init__.py',engine/'__init__.py')
        shutil.copyfile(__file__,engine/'scripts/d110.py')
    elif action=='fetch':
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(fetch,manifest()))
    elif action=='scan':
        for item in manifest():
            if item['sector'] in args[1:] or item['repository'] in args[1:]:
                scan(item,args[0])
