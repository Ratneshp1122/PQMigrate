"""Batch-1 development acquisition and bounded scans. Never executes target code."""
import concurrent.futures,hashlib,json,os,shutil,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
WORK=ROOT.parent/'study44-workspace'
OUT=ROOT/'review-artifacts/study44/batch01-initial'
ENV=dict(os.environ,GIT_TERMINAL_PROMPT='0',GIT_LFS_SKIP_SMUDGE='1',PYTHONIOENCODING='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(cmd,folder,name,cwd=None,timeout=180):
 start=time.monotonic();p=subprocess.Popen(cmd,cwd=cwd,env=ENV,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 try:out,err=p.communicate(timeout=timeout);status='completed'
 except subprocess.TimeoutExpired:
  subprocess.run(['taskkill','/PID',str(p.pid),'/T','/F'],capture_output=True);out,err=p.communicate();status='timeout'
 (folder/(name+'.stdout')).write_bytes(out);(folder/(name+'.stderr')).write_bytes(err)
 return {'command':cmd,'status':status,'exit_code':p.returncode,'seconds':time.monotonic()-start}
def save(p,obj):p.write_text(json.dumps(obj,indent=2),encoding='utf8')
def acquire(row):
 slug=row['repository'].replace('/','__');dest=WORK/'repos'/slug;ev=OUT/slug;ev.mkdir()
 record={'repository':row['repository'],'language':row['language'],'commit':row['pinned_commit'],'runs':{}}
 try:
  if dest.exists():raise RuntimeError('Acquisition destination already exists; verify before reuse')
  dest.mkdir(parents=True)
  commands=[['git','init',str(dest)],['git','-C',str(dest),'-c','credential.helper=','fetch','--depth=1',row['url'],row['pinned_commit']],['git','-C',str(dest),'-c','core.hooksPath=NUL','checkout','--detach','FETCH_HEAD']]
  for i,cmd in enumerate(commands):
   r=run(cmd,ev,f'acquire-{i}',timeout=180);record['runs'][f'acquire-{i}']=r
   if r['exit_code']!=0:raise RuntimeError('Git acquisition failed')
  head=subprocess.check_output(['git','-C',str(dest),'rev-parse','HEAD'],env=ENV,text=True).strip();assert head==row['pinned_commit']
  record['acquisition']='verified';record['licenses']=[{'path':p.name,'sha256':sha(p)} for p in dest.iterdir() if p.is_file() and p.name.lower().startswith(('license','copying','notice'))]
  record['license_status']='files_recorded_review_pending' if record['licenses'] else 'missing_root_license_review_required'
  names=subprocess.check_output(['git','-C',str(dest),'ls-files','-z'],env=ENV).decode('utf8').split('\0')
  scope=WORK/'scopes'/slug;scope.mkdir(parents=True);(scope/'.semgrepignore').write_text('# all materialized files are eligible\n')
  suffix={'.py','.go','.java','.js','.jsx','.ts','.tsx','.rs'};excluded={'.git','vendor','node_modules','third_party','third-party','dist','build','target'};ledger=[]
  for name in filter(None,names):
   rel=Path(name);p=dest/rel
   if p.suffix not in suffix:continue
   reason='excluded_directory' if any(x in excluded for x in rel.parts) else 'symlink_or_missing' if p.is_symlink() or not p.is_file() else None
   entry={'path':name,'included':reason is None,'reason':reason,'sha256':sha(p) if p.is_file() and not p.is_symlink() else None,'test_or_example':any('test' in x.lower() or 'example' in x.lower() for x in rel.parts)};ledger.append(entry)
   if reason is None:q=scope/rel;q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
  save(ev/'file-ledger.json',ledger);record['eligible_files']=sum(x['included'] for x in ledger)
 except Exception as e:record['acquisition']='failed';record['error']=str(e)
 save(ev/'record.json',record);return record

def main():
 OUT.mkdir(parents=True,exist_ok=False);WORK.mkdir(exist_ok=True)
 rows=[r for r in json.loads((ROOT/'experiments/study44/repositories.lock.json').read_text())['repositories'] if r['batch']==1]
 snap=OUT/'source/pqc_migration_tool';snap.mkdir(parents=True)
 for name in ['scanner','resolver','schema','mapper','risk','report','knowledge','exporters','experiments']:
  shutil.copytree(ROOT/name,snap/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
 for name in ['cli.py','__init__.py','requirements.txt']:shutil.copy2(ROOT/name,snap/name)
 save(OUT/'source-hashes.json',{str(p.relative_to(snap)):sha(p) for p in snap.rglob('*') if p.is_file()})
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:records=list(pool.map(acquire,rows))
 save(OUT/'acquisition-summary.json',records)
 for record in records:
  slug=record['repository'].replace('/','__');ev=OUT/slug;scope=WORK/'scopes'/slug
  if record['acquisition']!='verified':continue
  if record['language'] not in ['Python','Go']:
   record['pqmigrate']='unsupported_language';record['semgrep']='no_validated_rules_for_language'
  else:
   r=run([sys.executable,str(snap/'cli.py'),'scan',str(scope),'--format','json','--output',str(ev/'pqmigrate.json'),'--quiet'],ev,'pqmigrate')
   record['runs']['pqmigrate']=r
   if (ev/'pqmigrate.json').exists():
    try:report=json.loads((ev/'pqmigrate.json').read_text(encoding='utf-8-sig'));record['pqmigrate']='report_produced';record['report_records']=len(report.get('records',[]))
    except Exception as e:record['pqmigrate']='invalid_report';record['report_error']=str(e)
   else:record['pqmigrate']='no_report'
   def linux(p):return '/mnt/d/'+str(p.resolve())[3:].replace('\\','/')
   engine='semgrep'
   cmd=['wsl.exe','-d','Kali-linux','--',engine,'scan','--config',linux(snap/'experiments/semgrep-discovery.yml'),'--metrics=off','--disable-version-check','--json','--jobs','1','--no-git-ignore','--project-root',linux(scope),linux(scope)]
   record['runs']['semgrep']=run(cmd,ev,'semgrep')
   try:
    result=json.loads((ev/'semgrep.stdout').read_text(encoding='utf8'));record['semgrep']='report_produced';record['semgrep_findings']=len(result.get('results',[]));record['semgrep_errors']=len(result.get('errors',[]));record['semgrep_scanned_files']=len(result.get('paths',{}).get('scanned',[]))
   except Exception:record['semgrep']='no_valid_json'
  record['cryptoscan']='not_run_pending_pinned_executable';record['accuracy']='not_scored_no_adjudicated_gold'
  save(ev/'record.json',record);print(json.dumps({k:v for k,v in record.items() if k not in ['runs','licenses']}),flush=True)
 save(OUT/'summary.json',records)
if __name__=='__main__':main()
