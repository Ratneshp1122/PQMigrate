"""Summarize preserved Batch 1 observations; no inferred gold or accuracy."""
import csv,json
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'review-artifacts/study44/batch01-initial'
def rel(path,slug):return path.replace('\\','/').split('/scopes/'+slug+'/',1)[-1]
def main():
 records=json.loads((OUT/'summary.json').read_text());summary=[];queue=[]
 for r in records:
  slug=r['repository'].replace('/','__');ev=OUT/slug
  row={'repository':r['repository'],'language':r['language'],'acquisition':r['acquisition'],'eligible_files':r.get('eligible_files'),'pqmigrate':r.get('pqmigrate','not_run'),'semgrep':r.get('semgrep','not_run'),'accuracy':'not_scored'}
  if (ev/'pqmigrate.json').exists():
   p=json.loads((ev/'pqmigrate.json').read_text(encoding='utf-8-sig'));findings=[x['finding'] for x in p['records']]
   row.update(pqmigrate_files=p['files_scanned'],pqmigrate_records=len(findings),detection_types=dict(Counter(x['detection_type'] for x in findings)),roles=dict(Counter(x['role'] for x in findings)),report_errors=p['errors'])
   locations={(rel(x['location']['file_path'],slug),x['location']['line_number']) for x in findings if x['detection_type']!='import_lead'}
   try:s=json.loads((ev/'semgrep.stdout').read_text(encoding='utf8'))
   except Exception:s={}
   row.update(semgrep_candidates=len(s.get('results',[])),semgrep_files=len(s.get('paths',{}).get('scanned',[])),semgrep_errors=s.get('errors',[]))
   for x in s.get('results',[]):
    path=rel(x['path'],slug);line=x['start']['line']
    queue.append({'repository':r['repository'],'commit':r['commit'],'path':path,'line':line,'column':x['start']['col'],'rule':x['check_id'],'same_line_pqmigrate_nonimport':(path,line) in locations,'status':'unverified_engineering_candidate','source_url':f"https://github.com/{r['repository']}/blob/{r['commit']}/{path}#L{line}",'review_decision':'','review_reason':''})
  summary.append(row)
 (OUT/'comparison-unscored.json').write_text(json.dumps(summary,indent=2))
 if queue:
  with (OUT/'engineering-review-queue.csv').open('w',newline='',encoding='utf8') as f:w=csv.DictWriter(f,fieldnames=list(queue[0]));w.writeheader();w.writerows(queue)
 print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
