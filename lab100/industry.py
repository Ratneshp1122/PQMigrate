"""P06-P30. Offline aggregate evidence and prerequisite planning."""
import json, hashlib
from datetime import datetime,timezone
from pathlib import Path
import networkx as nx

FIELDS={"service","issuer","alg","count","start","end"}
ALGS={"RS256","PS256","ES256","EdDSA","HS256"}

def stamp(t):
    if type(t)!=str or len(t)!=20 or t[-1]!="Z":raise ValueError("UTC timestamp required")
    try:return datetime.strptime(t,"%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:raise ValueError("Invalid time") from None

def digest(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def ingest(rows,services,issuers,now):
    seen={}
    for row in rows:
        if type(row)!=dict or set(row)-FIELDS or FIELDS-set(row)-{"issuer"}:raise ValueError("Unexpected aggregate fields")
        service=row["service"]
        issuer=row.get("issuer")
        if (service not in services or issuer is not None and issuer not in issuers or row["alg"] not in ALGS
                or type(row["count"])!=int or not 0<row["count"]<=10**9):
            raise ValueError("Invalid aggregate")
        start,end=map(stamp,(row["start"],row["end"]))
        if not start<end<=now or (end-start).total_seconds()>86400:raise ValueError("Invalid interval")
        key=(service,issuer,row["alg"],start,end)
        if key in seen and seen[key]["count"]!=row["count"]:raise ValueError("Conflicting count")
        for s,i,a,l,r in seen:
            if key!=(s,i,a,l,r) and (s,i,a)==key[:3] and l<end and r>start:raise ValueError("Overlapping buckets")
        seen[key]=dict(row,issuer=issuer,stale=(now-end).days>=7,age_days=(now-end).days,ref=digest(row))
    return sorted(seen.values(),key=lambda r:r["ref"])

def observe(services,issuers,events):
    graph=nx.DiGraph()
    result=[]
    for name,c in services.items():
        for edge in [(name,c.get("library")),(c.get("library"),c.get("provider"))]:
            if all(edge):graph.add_edge(*edge)
        stream=[x for x in events if x["service"]==name]
        current=[x for x in stream if not x["stale"]]
        issues=[]
        if not c.get("refs"):issues.append("no source evidence")
        for field in ("owner","provider","library","exposure","retention_days","algorithm","version"):
            if c.get(field) in ("",None):issues.append("unknown "+field)
        if not current:issues.append("stale" if stream else "missing telemetry")
        if any(x["issuer"] is None for x in current):issues.append("unknown issuer")
        if current and {x["alg"] for x in current}!={c.get("algorithm")}:issues.append("algorithm conflict")
        for r in current:
            if r["issuer"]:graph.add_edge(name,r["issuer"])
        result.append(dict(service=name,owner=c.get("owner"),source=c.get("refs",[]),runtime=[r["ref"] for r in stream],
                           observations=sum(x["count"] for x in current),issues=issues,
                           quality="incomplete" if issues else "correlated at service only",
                           age_days=max((r["age_days"] for r in stream),default=None),
                           exposure=c.get("exposure"),retention_days=c.get("retention_days"),
                           fingerprint=digest([c,[(r['ref'],r['stale']) for r in stream],issuers])))
    return sorted(graph.edges),result

def schedule(tasks,edges):
    graph=nx.DiGraph()
    graph.add_nodes_from(tasks)
    graph.add_edges_from(edges)
    if set(graph)!=set(tasks):raise ValueError("Missing task")
    cycles=[sorted(g) for g in nx.strongly_connected_components(graph) if len(g)>1 or graph.has_edge(next(iter(g)),next(iter(g)))]
    blocked={n:list(t["issues"]) for n,t in tasks.items()}
    for n,t in tasks.items():
        if not t.get("owner"):blocked[n].append("unknown controller")
        if t.get("rollback") is not True:blocked[n].append("rollback required")
        if any(n in group for group in cycles):blocked[n].append("cycle")
    for n in graph:
        blocked[n].extend("blocked by "+p for p in sorted(nx.ancestors(graph,n)) if tasks[p]["issues"] or not tasks[p].get("owner") or tasks[p].get("rollback") is not True or any(p in g for g in cycles))
    order=list(nx.lexicographical_topological_sort(graph.subgraph([k for k in graph if not blocked[k]])))
    return dict(cycles=cycles,order=order,edges=sorted(graph.edges),tasks={n:dict(t,blockers=blocked[n],
        impact=len(nx.descendants(graph,n)),requires=sorted(graph.predecessors(n))) for n,t in tasks.items()})

def build(services,issuers,events):
    links,matrix=observe(services,issuers,events)
    tasks={}
    edges=[]
    def add(label,kind,owner,rollback,issues,refs):
        if label in tasks:
            t=tasks[label]
            if owner!=t["owner"]:t["owner"]=None
            t["rollback"] &= bool(rollback)
            t["refs"]=sorted(set(t["refs"]+refs))
            t["issues"]=sorted(set(t["issues"]+issues))
        else:tasks[label]=dict(kind=kind,owner=owner,rollback=rollback,issues=list(issues),refs=refs)
    for row in matrix:
        n=row["service"]
        c=services[n]
        refs=row["source"]+row["runtime"]
        provider="provider/"+(c.get("provider") or n)
        dep="library/"+n
        config="config/"+n
        verify="verify/"+n
        add(provider,"provider",c.get("platform"),c.get("rollback"),[] if c.get("provider") else ["no provider"],refs)
        add(dep,"dependency",c.get("owner"),c.get("rollback"),[] if c.get("version") else ["version missing"],refs)
        add(config,"configuration",c.get("owner"),c.get("rollback"),row["issues"],refs)
        add(verify,"application",c.get("owner"),c.get("rollback"),[] if c.get("compatible") is True else ["client compatibility pending"],refs)
        edges.extend([(provider,dep),(dep,config),(config,verify)])
        # Retain known verifier obligations even during a telemetry outage.
        observed={x["issuer"] for x in events if x["service"]==n}
        for issuer in observed.union(c.get("issuers",[])) or {None}:
            org=issuers.get(issuer,{})
            label="issue/"+(issuer or "unknown")
            add(label,"external coordination",org.get("owner"),org.get("rollback"),
                [] if org.get("ready") is True else ["issuer pending"],refs)
            edges.append((verify,label))
    return dict(observations=links,matrix=matrix,plan=schedule(tasks,edges))

def transition(record,state,actor,reason,time,fingerprint,test=None):
    now=stamp(time)
    if not actor.strip() or not reason.strip() or (record and stamp(record["time"])>=now):raise ValueError("Audit required")
    previous=record["state"] if record else None
    drift=record and record["fingerprint"]!=fingerprint
    if drift and state!="open":raise ValueError("Reopen first")
    if not drift and state not in {None:["open"],"open":["reviewed"],"reviewed":["verified","open"],"verified":["open"]}[previous]:
        raise ValueError("Invalid transition")
    if state=="verified" and (not test or test.get("passed") is not True or test.get("fingerprint")!=fingerprint or not test.get("artifact") or not stamp(record["time"])<=stamp(test["time"])<=now):
        raise ValueError("Current test required")
    return dict(state=state,actor=actor,time=time,reason=reason,fingerprint=fingerprint,test=test,previous=digest(record))

def demo():
    root=Path("docs/research/study44")
    cases=[json.loads(line) for line in Path("runtime/d75/industry-v1/assets.jsonl").read_bytes().splitlines()]
    chosen=next(x for x in cases if x["repository"]=="auth0__node-jsonwebtoken" and x["operation"]=="verify")
    base=dict(owner="application",platform="platform",provider="provider-A",version="demo-v1",library="jwt-adapter",
              algorithm="RS256",exposure="external",retention_days=7,rollback=True,compatible=True,issuers=["issuer-A"])
    services={"svc-A":dict(base,refs=[chosen["id"]]),"svc-B":dict(base,refs=[],compatible=False)}
    issuers={"issuer-A":dict(owner="vendor",ready=False,rollback=False)}
    now=stamp("2026-12-24T12:00:00Z")
    raw=[dict(service=n,issuer="issuer-A",alg="RS256",count=i+2,start="2026-12-23T09:00:00Z",end="2026-12-23T10:00:00Z") for i,n in enumerate(services)]
    events=ingest(raw,services,issuers,now)
    packet=build(services,issuers,events)
    (root/"P06_REGISTRY.json").write_text(json.dumps(dict(services=services,issuers=issuers),indent=2))
    (root/"P06_AGGREGATES.json").write_text(json.dumps(raw,indent=2))
    before=packet["matrix"][0]["fingerprint"]
    changed=dict(services)
    changed["svc-A"]=dict(changed["svc-A"],version="demo-v2")
    after=observe(changed,issuers,events)[1][0]["fingerprint"]
    log=[]
    for i,(state,reason) in enumerate(zip(["open","reviewed","verified","open"],["import","manual simulation","local TLS fixture only","provider drift"])):
        t=f"2026-12-24T12:0{i}:00Z"
        test=dict(passed=True,artifact=digest(json.loads((root/"D90_LAB.json").read_bytes())["tls"]),fingerprint=before,time=t) if i==2 else None
        log.append(transition(log[-1] if log else None,state,"simulator",reason,t,before if i<3 else after,test))
    packet.update(scope="Synthetic deployment overlay. No live traffic. Static verification candidate has unknown role. TLS state history is a simulation.",
                  provenance={chosen["id"]:{k:chosen[k] for k in ("repository","commit","path","line","operation")}},
                  events=events,configuration=services,issuers=issuers,history=log,
                  comparison=[dict(view=view,services=len(services),source_linked=sum(bool(c.get("refs")) for c in services.values()),
                                   configured=2 if i else 0,observed=len(events) if i==2 else 0,runtime_only=1 if i==2 else 0)
                              for i,view in enumerate(["static","with configuration","with aggregates"])])
    packet["snapshot"]=digest(packet)
    (root/"P30_DEMO.json").write_text(json.dumps(packet,indent=2)+"\n")
    print(packet["plan"]["order"],packet["snapshot"])

if __name__=="__main__":demo()
