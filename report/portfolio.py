"""Separate portfolio reports for decision makers, implementers and reviewers."""
import json,hashlib
from pathlib import Path
from collections import Counter

def executive(rows):
    ops=sum(x['operations'] for x in rows)
    answers=sum(x['answers'] for x in rows)
    return dict(projects=len(rows),complete=sum(x['status']=='complete' for x in rows),
        operations=ops,answered=answers,coverage=round(100*answers/ops,2) if ops else None,
        accuracy=None,release='internal review only')

def engineering(assets):
    return [dict(site=k,repository=a['repo'],revision=a['revision'],operation=a['operation'],
        location=a['advice']['source'],owner=a['owner'],decision=a['advice']['decision'],
        blockers=a['advice']['blockers'],target=a['advice']['target'],trace=a['evidence'])
        for k,a in sorted(assets.items())]

def controls(assets):
    return [dict(site=k,reference=a['advice'].get('reference','unmapped'),rules=a['advice']['rule_hash'],
        evidence=a['evidence'],assessment='unverified',owner_missing=not a['owner'])
        for k,a in sorted(assets.items())]

def delta(old,new):
    return {k:'added' if k not in old else 'missing' if k not in new else 'changed'
        for k in sorted(old.keys()|new.keys()) if old.get(k)!=new.get(k)}

def cbom_diff(before,after):
    def index(doc):
        out={}
        for x in doc['components']:
            k=x['bom-ref']
            if not k or k in out:raise ValueError('duplicate or empty component')
            out[k]=x
        return out
    return delta(index(before),index(after))

def manifest(files):
    pairs={}
    for p in files:
        if p.is_symlink() or p.name in pairs:raise ValueError('unsafe file selection')
        pairs[p.name]=hashlib.sha256(p.read_bytes()).hexdigest()
    return json.dumps(pairs,sort_keys=True,separators=(',',':')).encode()

def seal(files,private):
    data=manifest(files)
    return private.sign(data)

def verify(files,public,sig):
    public.verify(sig,manifest(files))
