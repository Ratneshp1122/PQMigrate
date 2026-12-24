"""D73-D75 offline pilot. No model output enters scanner evidence or patch decisions."""
import ast
import collections
import json
import re
import sys
from pathlib import Path

import numpy as np
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC
from .dataset import load, OUT, STUDY, canonical, digest, freeze, read

SEED=75


def normalized(src):
    tree=ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node,ast.FunctionDef):node.name="func"
        if isinstance(node,ast.Constant) and isinstance(node.value,str):
            node.value=re.sub(r"\d+","N",node.value)
    return ast.unparse(tree)


def features(src):
    tree=ast.parse(src)
    result=collections.Counter()
    for n in ast.walk(tree):
        if isinstance(n,(ast.Import,ast.ImportFrom)):
            for m in n.names:result["import:"+str(getattr(n,"module",""))+":"+m.name]+=1
        if isinstance(n,ast.Call):
            name=ast.unparse(n.func).split(".")[-1]
            result["api:"+name]+=1
            for i,arg in enumerate(n.args):
                result[f"{name}:{i}:{type(arg).__name__}"]+=1
                if isinstance(arg,ast.Constant):result["constant:"+type(arg.value).__name__]+=1
            for k in n.keywords:
                result["kw:"+str(k.arg)]+=1
            if isinstance(n.func,ast.Attribute) and isinstance(n.func.value,ast.Call):
                result["receiver:"+ast.unparse(n.func.value.func).split(".")[-1]+"->"+name]+=1
    return dict(result) or {"empty":1}


def graph_features(src):
    import networkx as nx
    g=nx.DiGraph()
    bindings={}
    tree=ast.parse(src)
    # Only synthetic straight-line snippets. Node names never include case IDs.
    for fn in [tree]+[n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef)]:
        bindings.clear()
        for stmt in fn.body:
            if not isinstance(stmt,(ast.Assign,ast.Expr,ast.Return)):continue
            def visit(n):
                if isinstance(n,ast.Name):return bindings.get(n.id,"input")
                if isinstance(n,ast.Attribute):return visit(n.value)
                if isinstance(n,ast.Call):
                    name=ast.unparse(n.func).split(".")[-1]
                    key=(name,n.lineno,n.col_offset)
                    g.add_node(key)
                    if isinstance(n.func,ast.Attribute):g.add_edge(visit(n.func.value),key,kind="receiver")
                    for i,arg in enumerate(n.args):g.add_edge(visit(arg),key,kind="arg"+str(i))
                    return key
                return "literal"
            value=visit(stmt.value)
            if isinstance(stmt,ast.Assign):
                for t in stmt.targets:
                    if isinstance(t,ast.Name):bindings[t.id]=value
    def label(x):return x[0] if isinstance(x,tuple) else x
    counts=collections.Counter({"nodes":len(g),"edges":g.number_of_edges()})
    for a,b,d in g.edges(data=True):
        counts[f"{label(a)}:{d['kind']}:{label(b)}"]+=1
        for c in g.successors(b):
            counts[f"path:{label(a)}>{label(b)}>{label(c)}"]+=1
    return dict(counts)


def data():
    cases=load("synthetic")
    valid=[c for c in cases if c["accounting"]=="evaluated"]
    src=[normalized(c["source"]) for c in valid]
    y=np.array([c["gold"]["role"] for c in valid])
    groups=np.array([digest(s.encode()) for s in src])
    if len(valid)!=68 or len(cases)!=72:raise ValueError("Unexpected pilot")
    splits=list(StratifiedGroupKFold(4,shuffle=True,random_state=SEED).split(src,y,groups))
    for train,test in splits:
        if set(groups[train]) & set(groups[test]):raise ValueError("Template leakage")
    return valid,src,y,splits


def score(y,pred):
    answers=pred!="unknown"
    matches=(pred==y)
    return dict(correct=int(matches.sum()),total=len(y),answered=int(answers.sum()),
                correct_answers=int((matches&answers).sum()),false_on_controls=int((answers&(y=="unknown")).sum()),
                macro_f1=round(float(f1_score(y,pred,average="macro",zero_division=0)),4))


def run(phase,embeddings=None):
    cases,src,y,splits=data()
    matrix=[features(s) for s in src]
    models={}
    if phase=="73":
        models={"logistic":LogisticRegression(max_iter=1500,random_state=SEED),
                "forest":RandomForestClassifier(n_estimators=120,random_state=SEED,n_jobs=1),
                "boosting":GradientBoostingClassifier(random_state=SEED,n_estimators=50),
                "svm":LinearSVC(random_state=SEED,max_iter=5000)}
    elif phase=="74":
        models={k:LogisticRegression(max_iter=1500,random_state=SEED) for k in embeddings}
    elif phase=="75":
        models={k:LogisticRegression(max_iter=1500,random_state=SEED) for k in ("graph","api_plus_graph")}
    else: raise ValueError(phase)
    predictions={}
    baseline=read(OUT/"deterministic.json")
    predictions["rules"]=[baseline[c["id"]] for c in cases]
    fold_ids=[None]*len(y)
    for name,clf in models.items():
        pred=[None]*len(y)
        for fold,(train,test) in enumerate(splits):
            if phase=="74":
                x=embeddings[name]
                engine=make_pipeline(StandardScaler(),clf)
                engine.fit(x[train],y[train])
                labels=engine.predict(x[test])
            else:
                x=matrix if phase=="73" else [dict(**(f if name=="api_plus_graph" else {}),**graph_features(s)) for f,s in zip(matrix,src)]
                engine=make_pipeline(DictVectorizer(sparse=False),StandardScaler(),clf)
                engine.fit([x[i] for i in train],y[train])
                labels=engine.predict([x[i] for i in test])
            for i,value in zip(test,labels):
                pred[i]=str(value)
                fold_ids[i]=fold
        predictions[name]=pred
    stats={k:score(y,np.array(v)) for k,v in predictions.items()}
    result=dict(scope="Exposed synthetic pilot only. Four folds grouped by normalized source. Unknown includes negative controls.",
                seed=SEED,parse_failures=4,groups=len(set(src)),scores=stats,
                cases=[dict(id=c["id"],fold=fold_ids[i],gold=y[i],predictions={k:v[i] for k,v in predictions.items()})
                       for i,c in enumerate(cases)])
    if phase=="74":result["models"]={k:(Path("runtime/d75-models")/k/"revision.txt").read_text() for k in models}
    (STUDY/f"D{phase}_PILOT.json").write_bytes(canonical(result)+b"\n")
    print(stats,flush=True)


if __name__=="__main__":run(sys.argv[1])
