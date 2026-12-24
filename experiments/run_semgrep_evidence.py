"""Run a pinned Semgrep development baseline and preserve evidence; no gold scoring."""
import argparse, hashlib, json, os, platform, subprocess, time
from pathlib import Path

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def capture(command, output, name, env, timeout):
    start=time.monotonic()
    try:
        r=subprocess.run(command,env=env,capture_output=True,timeout=timeout)
        status='completed'; code=r.returncode; stdout=r.stdout; stderr=r.stderr
    except OSError as e:
        status='launch_failure';code=None;stdout=b'';stderr=str(e).encode()
    except subprocess.TimeoutExpired as e:
        status='timeout';code=None;stdout=e.stdout or b'';stderr=e.stderr or b''
    (output/(name+'.stdout')).write_bytes(stdout)
    (output/(name+'.stderr')).write_bytes(stderr)
    return {'command':command,'status':status,'exit_code':code,'seconds':time.monotonic()-start,'stdout_sha256':hashlib.sha256(stdout).hexdigest(),'stderr_sha256':hashlib.sha256(stderr).hexdigest()}

def main():
    p=argparse.ArgumentParser();p.add_argument('--engine',required=True);p.add_argument('--rules',type=Path,required=True);p.add_argument('--target',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=False)
    env=dict(os.environ,SEMGREP_SEND_METRICS='off',SEMGREP_ENABLE_VERSION_CHECK='0')
    env['SEMGREP_SETTINGS_FILE']=str(a.output.resolve()/'settings.yml')
    report={'scope':'development rule validation and discovery; no independently labeled accuracy','expected_version':'1.183.0','platform':platform.platform(),'rules_sha256':digest(a.rules),'runner_sha256':digest(Path(__file__)),'runs':{}}
    report['runs']['version']=capture([a.engine,'--version'],a.output,'version',env,30)
    version=(a.output/'version.stdout').read_text().strip()
    if version!='1.183.0':
        report['blocked']='engine version mismatch or unavailable';(a.output/'manifest.json').write_text(json.dumps(report,indent=2));raise SystemExit(1)
    report['files']=[{'path':str(x.relative_to(a.target)),'sha256':digest(x)} for x in sorted(a.target.rglob('*')) if x.is_file() and not x.is_symlink() and x.suffix in {'.py','.go'}]
    for name,command in [
        ('validate',[a.engine,'scan','--validate','--config',str(a.rules),'--metrics=off','--disable-version-check']),
        ('scan',[a.engine,'scan','--config',str(a.rules),'--metrics=off','--disable-version-check','--json','--jobs','1','--no-git-ignore','--project-root',str(a.target.resolve()),str(a.target.resolve())])]:
        report['runs'][name]=capture(command,a.output,name,env,180)
    try:
        result=json.loads((a.output/'scan.stdout').read_text())
        report['findings']=len(result.get('results',[]));report['engine_errors']=result.get('errors',[])
        report['scanned_files']=result.get('paths',{}).get('scanned',[])
        expected=set(); prohibited=set()
        for item in report['files']:
            for line,text in enumerate((a.target/item['path']).read_text(encoding='utf-8-sig').splitlines(),1):
                for marker,dest in [('ruleid:',expected),('ok:',prohibited)]:
                    if marker in text:dest.add((Path(item['path']).name,line+1,text.split(marker,1)[1].strip()))
        actual={(Path(x['path']).name,x['start']['line'],x['check_id'].split('.')[-1]) for x in result.get('results',[])}
        report['fixture_assertions']={'expected':len(expected),'actual':len(actual),'missing':sorted(expected-actual),'unexpected':sorted(actual-expected),'negative_matches':sorted(actual & prohibited)}
        report['fixture_checks_passed']=bool(expected) and actual==expected and not (actual & prohibited)

    except (ValueError,OSError) as e:report['output_error']=str(e)
    report['success']=all(r['status']=='completed' and r['exit_code']==0 for r in report['runs'].values()) and not report.get('engine_errors') and not report.get('output_error') and report.get('fixture_checks_passed',False) and len(report.get('scanned_files',[]))==len(report['files'])
    (a.output/'manifest.json').write_text(json.dumps(report,indent=2))
    print(json.dumps({'success':report['success'],'findings':report.get('findings'),'manifest':str(a.output/'manifest.json')}))
    raise SystemExit(0 if report['success'] else 1)

if __name__=='__main__':main()
