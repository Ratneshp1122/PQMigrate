"""Layered component readiness, inspired by the BNB public tracker. No chain interaction."""
from .advisory import evaluate,fingerprint
import json,sqlite3
from graphlib import TopologicalSorter,CycleError
from collections import Counter

def inventory(org,repo,revision,findings,config):
    assets={}
    for f in findings:
        loc=f['location']
        key=fingerprint([org,repo,loc['file_path'],loc['line_number'],loc['column'],f['operation'],f['primitive_name']])
        if key in assets:raise ValueError('duplicate site')
        c=config.get(key,{})
        advice=evaluate(f,c)
        assets[key]=dict(id=key,org=org,repo=repo,revision=revision,owner=c.get('owner'),
          evidence=fingerprint([revision,f,c,advice]),advice=advice,operation=f['operation'],
          rollback=c.get('rollback') is True,dependencies=c.get('requires',[]))
    return assets

LAYERS=('capability','transport','identity','research','unclassified')
def layer(a):
    role=a['advice']['role']
    return {'signature':'identity','certificate_identity':'identity','protocol':'transport',
            'key_establishment':'transport','key_transport':'transport',
            'hash':'capability','mac':'capability','encryption':'capability',
            'pairing':'research'}.get(role,'unclassified')

def matrix(assets):
    result={}
    for name in LAYERS:
        group=[a for a in assets.values() if layer(a)==name]
        states=Counter('unknown' if a['advice']['decision']=='ABSTAIN' else 'blocked'
            if a['advice']['blockers'] or not a.get('owner') or not a.get('rollback')
            else 'lab_only' for a in group)
        result[name]=dict(count=len(group),states=dict(states),least=next((x for x in
            ['unknown','blocked','lab_only'] if states[x]),'unobserved'))
    return result

def prerequisites(tasks):
    graph={}
    for k,t in tasks.items():
        deps=t.get('requires',[])
        if not isinstance(deps,list) or any(d not in tasks for d in deps):
            raise ValueError('unresolved prerequisite')
        if any(t['org']!=tasks[d]['org'] for d in deps):raise ValueError('cross tenant edge')
        graph[k]=sorted(set(deps))
    for k,t in tasks.items():
        if t.get('kind')=='issuer':
            consumers=t.get('verifiers',[])
            if not consumers or any(v not in tasks or tasks[v].get('kind')!='verifier'
                or tasks[v]['org']!=t['org'] for v in consumers):
                raise ValueError('unverified consumer inventory')
            graph[k]=sorted(set(graph[k])|set(consumers))
    return graph

def schedule(tasks):
    graph=prerequisites(tasks)
    ts=TopologicalSorter(graph)
    try:ts.prepare()
    except CycleError:pass
    queue=[];blocked={};waves=[]
    while ts.is_active():
        ready=sorted(ts.get_ready());wave=[]
        for k in ready:
            t=tasks[k]
            reasons=list(t.get('issues',[]))
            if not t.get('owner'):reasons.append('owner missing')
            if t.get('rollback') is not True:reasons.append('rollback missing')
            if t.get('evidence_verified') is not True:reasons.append('missing verification')
            reasons.extend('blocked by '+d for d in graph[k] if d in blocked)
            if reasons:blocked[k]=reasons
            else:wave.append(k)
        if wave:waves.append(wave)
        queue.extend(wave)
        ts.done(*ready)
    for k in sorted(set(tasks)-set(queue)-set(blocked)):blocked[k]=['cycle or dependent on cycle']
    return dict(order=queue,waves=waves,blocked=blocked,requires=graph)

def monitor(db,org,repo,assets):
    if any(a['org']!=org or a['repo']!=repo for a in assets.values()):raise ValueError('scope')
    current={k:a['evidence'] for k,a in assets.items()}
    db.execute('CREATE TABLE IF NOT EXISTS observations(org TEXT,repo TEXT,data TEXT,PRIMARY KEY(org,repo))')
    with db:
        row=db.execute('SELECT data FROM observations WHERE org=? AND repo=?',(org,repo)).fetchone()
        old=json.loads(row[0]) if row else {}
        changes={k:('missing' if k not in current else 'new' if k not in old else 'reopen')
                 for k in sorted(old.keys()|current.keys()) if old.get(k)!=current.get(k)}
        db.execute('INSERT OR REPLACE INTO observations VALUES(?,?,?)',(org,repo,json.dumps(current)))
    return changes
