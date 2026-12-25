"""Compare every D110 site with D150 and emit an aggregate portfolio from real reports."""
import sys,json,csv,sqlite3
from pathlib import Path
from collections import Counter
from d150_scan import RUN,STUDY,ROOT,rows,sites,work,read,save
sys.path.insert(0,str(ROOT))
from mapper.readiness import inventory,matrix,schedule,monitor
from report.portfolio import executive,engineering,controls,delta
from d150_ci import regressions
from lab100.evaluation import research_gate

def compare(r):
    folder=RUN/r['repository'].replace('/','__')
    if not (folder/'ok').exists():raise ValueError('replay missing '+r['repository'])
    report=read(folder/'report.json')
    meta=read(folder/'provenance.json')
    old=sites(read(work(r)/r['scope']/'report.json'))
    new=sites(report)
    if meta['source_commit']!=r['commit']:raise ValueError('pin mismatch')
    review={x['finding']['id']:x['migration_review'] for x in report['records'] if 'migration_review' in x}
    for f in new.values():
        if f['id'] not in review:raise ValueError('missing mapper review')
    diff=[]
    for k,v in old.items():
        current=new.get(k,{}).get('role','missing')
        if current!=v['role']:
            diff.append(dict(repository=r['repository'],path=k[0],line=k[1],column=k[2],algorithm=k[3],
                operation=k[4],before=v['role'],after=current))
    answered=lambda x:x['role']!='unknown'
    hints=report['consumer_hints']
    skipped=report['skipped_files']
    errors=len(report['errors'])
    omissions=len(read(folder/'skips.json'))
    record=dict(repository=r['repository'],sector=r['sector'],revision=r['commit'],
        snapshot=meta['snapshot_sha256'],engine=meta['analyzer_tree_sha256'],
        status='partial' if errors or skipped or omissions or r['scope']=='scoped' else 'complete',
        files=report['files_scanned'],operations=len(new),answers=sum(map(answered,new.values())),
        before=int(r['answered']),errors=errors,new_errors=max(0,errors-int(r['errors'])),
        excluded=omissions,matched=meta['snapshot_sha256']==r['snapshot'],
        missing_sites=len(old.keys()-new.keys()),added_sites=len(new.keys()-old.keys()),
        lost=sum(answered(v) and (k not in new or not answered(new[k])) for k,v in old.items()),
        changed=sum(answered(v) and k in new and answered(new[k]) and v['role']!=new[k]['role'] for k,v in old.items()),
        hints=len(hints),cross_package=sum('candidate_path' in h for h in hints))
    return record,diff,new

def main():
    records=[];changed=[];assets={};db=sqlite3.connect(RUN/'portfolio.sqlite')
    for r in rows():
        row,changes,new=compare(r)
        records.append(row);changed.extend(changes)
        items=inventory('public-study',r['repository'],r['commit'],new.values(),{})
        monitor(db,'public-study',r['repository'],items)
        assets.update(items)
    db.close()
    if len(records)!=54 or len({r['engine'] for r in records})!=1 or regressions(records):
        raise ValueError(regressions(records))
    if len(assets)!=sum(r['operations'] for r in records):raise ValueError('asset mismatch')
    summary=executive(records)
    tasks={k:dict(org=a['org'],owner=a['owner'],rollback=a['rollback'],requires=a['dependencies'],
        issues=a['advice']['blockers'],evidence_verified=False) for k,a in assets.items()}
    plan=schedule(tasks)
    data=dict(summary=summary,projects=records,layers=matrix(assets),
        targets=dict(Counter(a['advice']['target'] or 'Abstain' for a in assets.values())),
        decisions=dict(Counter(a['advice']['decision'] for a in assets.values())),
        scheduling=dict(blocked=len(plan['blocked']),ready=len(plan['order'])),
        changes=changed,regressions=regressions(records),research=research_gate(None,443/623),
        lab=read(STUDY/'D140_LAB.json'))
    for name,obj in [('D150_PORTFOLIO',data),('D150_ENGINEERING',engineering(assets)),
                     ('D150_CONTROLS',controls(assets)),('D150_SCHEDULE',plan)]:
        (STUDY/(name+'.json')).write_text(json.dumps(obj,sort_keys=True,indent=2)+'\n',encoding='utf8',newline='\n')
    save(STUDY/'D150_REPLAY.csv',records)
    (ROOT/'frontend/src/study150.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')
    template=(ROOT/'scripts/d150_dashboard.html').read_text(encoding='utf8')
    (STUDY/'D150_DASHBOARD.html').write_text(template.replace('__PORTFOLIO__',json.dumps(data).replace('<',r'\u003c')),encoding='utf8',newline='\n')
    print(summary,data['targets'],data['scheduling'])
    print('hints',sum(r['hints'] for r in records),sum(r['cross_package'] for r in records))

if __name__=='__main__':main()
