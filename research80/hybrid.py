"""D76–78. Calibrated review hints. Never modify operation evidence."""
import os
for var in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[var]="1"
import json
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics.pairwise import cosine_similarity
from research75.models import data,SEED
from research75.dataset import OUT,STUDY,load,read,canonical,digest,freeze

def combine(rule,guess,confidence,threshold,ood=False,conflict=False):
    known=rule not in (None,"unknown","")
    different=known and guess not in (None,"unknown",rule)
    hint=not known and not (ood or conflict) and guess not in (None,"unknown") and confidence>=threshold
    return dict(rule=rule,model=guess,score=round(float(confidence),5),out_of_distribution=bool(ood),
                conflict=bool(conflict or different),hint=guess if hint else None,
                reported_role=rule if known else "unknown",review=bool(not known or conflict or different),auto_patch=False)


def reliability(conf,ok):
    bins=[]
    for i in range(5):
        sel=(conf>=i/5)&(conf<((i+1)/5) if i<4 else conf<=1)
        if sel.any():
            bins.append(dict(lower=i/5,n=int(sel.sum()),confidence=float(conf[sel].mean()),accuracy=float(ok[sel].mean())))
    return dict(bins=bins,ece=sum(b["n"]*abs(b["accuracy"]-b["confidence"]) for b in bins)/len(ok) if len(ok) else None)


def curve(conf,ok):
    return [dict(threshold=t,covered=int((conf>=t).sum()),coverage=float((conf>=t).mean()),
                 risk=float(1-ok[conf>=t].mean()) if (conf>=t).any() else None)
            for t in (0.,.5,.65,.75,.85,.9,.95,.99,1.)]


def threshold(conf,ok):
    return next((r["threshold"] for r in curve(conf,ok) if r["threshold"]>=.5 and r["covered"]>=5 and r["risk"]<=.05),1.01)


def priority(pred,asset,industry,observed):
    flags=[]
    if pred["role"]=="unknown":flags.append(("unresolved",3))
    if industry.get("proposal"):flags.append(("new_path",5))
    if not asset["provider"] or not asset.get("version"):flags.append(("provider_gap",1))
    if asset["operation"] in {"exchange","sign","decrypt","encrypt","parse"}:flags.append(("key_context",2))
    if asset["language"]!="python":flags.append(("outside_python_pilot",1))
    if asset["algorithm"] not in observed:flags.append(("unfamiliar_primitive",2))
    if pred.get("conflict"):flags.append(("conflict",5))
    if pred.get("score") is not None and pred["score"]<.75:flags.append(("low_confidence",3))
    return dict(id=asset["id"],priority=sum(v for _,v in flags),reasons=[f for f,_ in flags])


def run():
    cases,src,y,folds=data()
    vectors=np.load(OUT/"unixcoder-base.npy",allow_pickle=False)
    if vectors.shape!=(len(y),768) or not np.isfinite(vectors).all():raise ValueError("Wrong embeddings")
    rules=read(OUT/"deterministic.json")
    decisions=[]
    for fold,(train,test) in enumerate(folds):
        cal=folds[(fold+1)%len(folds)][1]
        fit=np.setdiff1d(train,cal)
        if set(src[i] for i in fit)&set(src[i] for i in list(cal)+list(test)):raise ValueError("Template leakage")
        learner=make_pipeline(StandardScaler(),LogisticRegression(max_iter=1500,random_state=SEED))
        learner.fit(vectors[fit],y[fit])
        pred=learner.predict(vectors[cal])
        correct=(pred==y[cal]).astype(int)
        raw=learner.predict_proba(vectors[cal]).max(1)
        if len(set(correct))==2:
            model=LogisticRegression(random_state=SEED).fit(raw[:,None],correct)
            def adjust(c):return model.predict_proba(c[:,None])[:,1]
        else:
            def adjust(c):return np.full(len(c),(correct.sum()+1)/(len(correct)+2))
        cutoff=threshold(adjust(raw),correct)
        similarity=cosine_similarity(vectors[fit])
        np.fill_diagonal(similarity,-1)
        floor=float(np.quantile(similarity.max(1),.05))
        scores=learner.predict_proba(vectors[test]).max(1)
        adj=adjust(scores)
        near=cosine_similarity(vectors[test],vectors[fit]).max(1)
        for i,j in enumerate(test):
            key=cases[j]["id"]
            guess=str(learner.predict(vectors[j:j+1])[0])
            decisions.append(dict(case=key,fold=fold,threshold=cutoff,raw=float(scores[i]),gold=y[j],
                **combine(rules[key],guess,adj[i],cutoff,near[i]<floor)))
    decisions.sort(key=lambda d:d["case"])
    conf=np.array([x["score"] for x in decisions])
    ok=np.array([x["model"]==x["gold"] for x in decisions])
    raw=np.array([x["raw"] for x in decisions])
    hints=[x for x in decisions if x["hint"]]
    summary=dict(scope="synthetic grouped pilot only; fold-specific calibration and threshold",
                 before=reliability(raw,ok),after=reliability(conf,ok),risk_coverage=curve(conf,ok),
                 hints=len(hints),wrong_hints=sum(x["hint"]!=x["gold"] for x in hints),
                 ood=sum(x["out_of_distribution"] for x in decisions),conflicts=sum(x["conflict"] for x in decisions),
                 decisions=decisions)
    (STUDY/"D77_CALIBRATION.json").write_bytes(canonical(summary))
    inventory=[json.loads(s) for s in (OUT/"industry-v1/assets.jsonl").read_bytes().splitlines()]
    queue=sorted([priority(x["evidence"],x,x["industry"],{"RSA"}) for x in inventory if x["evidence"]["role"]=="unknown" or x["industry"].get("proposal")],
                 key=lambda x:(-x["priority"],x["id"]))
    freeze(Path("runtime/d80"),{"queue-v1.json":canonical(queue)})
    print("Review queue",len(queue),"ECE",summary["before"]["ece"],summary["after"]["ece"],"hints",len(hints))


def intake(folder,assets):
    """Admit only a complete adjudicated export and retain its development provenance."""
    blob=(folder/"frozen.json").read_bytes()
    if digest(blob)!=(folder/"frozen.sha256").read_text().strip():raise ValueError("Changed review")
    report=json.loads(blob)
    packet=read(folder/"packet.json")
    ids={x["id"] for x in packet}
    if len(packet)!=len(ids) or not ids or report["packet_hash"]!=digest(canonical(packet)) or set(report["final"])!=ids:
        raise ValueError("Packet mismatch")
    known={x["id"]:x for x in assets}
    history={(user,uid):rest[:4] for user,uid,*rest in report["history"]}
    if len(history)!=len(report["history"]) or len(history)!=3*len(ids):raise ValueError("Incomplete decisions")
    for x in packet:
        uid=x["id"]
        if any(known[uid][k]!=x[k] for k in ("commit","path","line","source_sha256")):raise ValueError("Drift")
        if not all((u,uid) in history for u in ("reviewer-a","reviewer-b","adjudicator")):raise ValueError("Missing reviewer")
        if history["adjudicator",uid]!=report["final"][uid]:raise ValueError("Invalid decision")
    return canonical(dict(split="exposed_development",packet=report["packet_hash"],labels=report["final"]))


if __name__=="__main__":
    run()
    folder=OUT/"round1"
    if (folder/"frozen.json").exists():
        freeze(Path("runtime/d80"),{"review-v2.json":intake(folder,load("assets"))})
