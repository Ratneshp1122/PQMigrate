"""Portable D150 verification. Engineering success does not authorize release."""
from pathlib import Path
import json,csv,hashlib
from collections import Counter
from d150_ci import regressions
ROOT=Path(__file__).resolve().parents[1]
STUDY=ROOT/'docs/research/study44'
def load(name):
    return json.loads((STUDY/name).read_text(encoding='utf8'))

def gate():
    d=load('D150_PORTFOLIO.json')
    rows=d['projects']
    with (STUDY/'D106_RESULTS.csv').open() as f:
        previous={r['repository']:r for r in csv.DictReader(f)}
    with (STUDY/'D150_REPLAY.csv').open() as f:
        assert list(csv.DictReader(f))==[{k:str(v) for k,v in r.items()} for r in rows]
    assert len(rows)==len({x['repository'] for x in rows})==54
    assert len({r['engine'] for r in rows})==1 and not regressions(rows)
    for r in rows:
        old=previous[r['repository']]
        assert old['snapshot']==r['snapshot'] and r['revision']==old['commit']
        assert int(old['answered'])==r['before'] and int(old['files'])==r['files']
        assert r['status']==old['status'] and int(old['operations'])+r['added_sites']==r['operations']
    n=sum(r['operations'] for r in rows)
    a=sum(r['answers'] for r in rows)
    assert n==d['summary']['operations'] and a==d['summary']['answered']
    assert n==sum(d['targets'].values())==sum(d['decisions'].values())==sum(x['count'] for x in d['layers'].values())
    assert d['summary']['coverage']==round(100*a/n,2)
    assert d['summary']['accuracy'] is None and not d['lab']['production_authorized']
    assert d['lab']['rollback'] and d['lab']['approval']=='pending'
    assert d['lab']==load('D140_LAB.json')
    assert d==json.loads((ROOT/'frontend/src/study150.json').read_text(encoding='utf8'))
    actions=load('D150_ENGINEERING.json')
    controls=load('D150_CONTROLS.json')
    assert len(actions)==len(controls)==n
    assert {a['site']:a['trace'] for a in actions}=={c['site']:c['evidence'] for c in controls}
    assert Counter(a['target'] or 'Abstain' for a in actions)==d['targets']
    assert all(c['assessment']=='unverified' for c in controls)
    assert len(load('D150_SCHEDULE.json')['blocked'])==d['scheduling']['blocked']==n
    assert d['scheduling']['ready']==0
    assert not d['research']['passed']
    return dict(engineering='passed',commercial_beta='hold',independent_evaluation='pending',
        blockers=['Independent blinded labels and advice review','Production tenant and identity tests',
                  'Private repository connector approval','Staging failover, recovery and security review',
                  'Deployment provider, client, key custody and rollback evidence'])
if __name__=='__main__':
    print(json.dumps(gate(),indent=2))
