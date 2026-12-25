"""Offline operator plan. Only accepts public D150 study site identifiers and sanitized configuration."""
import sys,json,sqlite3,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from mapper.readiness import evaluate,matrix,monitor,schedule,fingerprint
from report.portfolio import engineering
from worker.controls150 import key_inventory,certificates
from d150_scan import RUN,rows,read,sites

def build(config,db):
    org=config['org']
    if not isinstance(org,str) or not org.strip():raise ValueError('missing organisation')
    inventory={}
    for r in rows():
        repo=r['repository']
        findings=sites(read(RUN/repo.replace('/','__')/'report.json'))
        for loc,f in findings.items():
            key=fingerprint(['public-study',repo,*loc[:3],loc[4],loc[3]])
            inventory[key]=(repo,r['commit'],f)
    assets={};tasks={}
    for key,c in config['sites'].items():
        if key not in inventory:raise ValueError('unknown site')
        repo,revision,f=inventory[key]
        if c.get('revision')!=revision:raise ValueError('stale revision')
        advice=evaluate(f,c)
        evidence=fingerprint([org,key,revision,f,advice,c])
        owner=c.get('owner')
        rollback=c.get('rollback') is True
        assets[key]=dict(org=org,repo=repo,operation=f['operation'],revision=revision,
            advice=advice,owner=owner,rollback=rollback,evidence=evidence)
        tasks[key]=dict(org=org,owner=owner,rollback=rollback,issues=advice['blockers'],
            requires=c.get('requires',[]),kind=c.get('kind','review'),verifiers=c.get('verifier_sites',[]),
            evidence_verified=advice['decision']=='LAB_CANDIDATE' and bool(c.get('test_ref')))
    plan=schedule(tasks)
    updates={}
    for repo in sorted({v['repo'] for v in assets.values()}):
        updates[repo]=monitor(db,org,repo,{k:v for k,v in assets.items() if v['repo']==repo})
    return dict(layers=matrix(assets),changes=updates,plan=plan,engineering=engineering(assets),
                scope='operator-supplied, lab only',production_authorized=False)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('config',type=Path)
    p.add_argument('--db',type=Path,default=RUN/'plan.sqlite')
    args=p.parse_args()
    config=read(args.config)
    with sqlite3.connect(args.db) as db:
        result=build(config,db)
    if 'kms_export' in config:
        result['kms']=key_inventory(config['kms_export'],config.get('bindings',{}))
    if 'public_chain' in config:
        result['certificates']=certificates(Path(config['public_chain']).read_text(),config.get('tls_observations',[]))
    print(json.dumps(result,indent=2))
