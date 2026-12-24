"""Assemble public-safe dashboard data. No raw repositories, tokens or customer reports."""
from collections import Counter
from pathlib import Path
import csv,hashlib,html,json,re
from .evaluation import research_gate

ROOT=Path("docs/research/study44")
def read(name):return json.loads((ROOT/name).read_bytes())
def rows(name):return list(csv.DictReader((ROOT/name).read_text(encoding="utf-8-sig").splitlines()))
def percent(a,b):return f"{100*a/b:.1f}%" if b else "No sites"
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def run():
    inventory=[json.loads(line) for line in Path("runtime/d75/industry-v1/assets.jsonl").read_bytes().splitlines()]
    replay=rows("D80_REPLAY.csv")
    baseline=[x for x in rows("D70s_REPLAY.csv") if x["group"]=="batch"]
    answered,total=[sum(int(x[k]) for x in baseline) for k in ("fixed_answers","fixed_sites")]
    status=Counter(x["status"] for x in replay)
    n=len(inventory)
    known=sum(x["evidence"]["role"]!="unknown" for x in inventory)
    if sum(int(x["sites"]) for x in replay)!=n+1 or len(replay)!=57 or (known,n)!=(1922,2372):
        raise ValueError("Reconcile cohort drift before publishing")
    calibration=read("D77_CALIBRATION.json")
    demo=read("P30_DEMO.json")
    lab=read("D90_LAB.json")
    queue=json.loads(Path("runtime/d80/queue-v1.json").read_bytes())
    tools=[]
    results={}
    if (ROOT/"D99_AST.json").exists():
        for r in read("D99_AST.json")["results"]:
            results[r["repository"]]=r
            tools.append(["ast-grep",r["repository"],r["status"],r["lines"],r["common_lines"]])
    if (ROOT/"D79_INVENTORY.json").exists():
        for r in read("D79_INVENTORY.json")["results"]:
            if r["repository"] not in results or results[r["repository"]]["manifest"]!=r["manifest"]:raise ValueError("Unequal tool inputs")
            for key in ("semgrep","cryptoscan"):
                t=r[key]
                tools.append([key,r["repository"],t["status"],t["lines"],t["common_lines"]])
    gate=research_gate(None,answered/total)
    summary=dict(release="HOLD",candidate="v1.0.0-rc.1 (proposed only)",attempts=len(replay),status=status,
        distinct_repositories=len(set(x["repository"] for x in replay)),languages=sorted(set(x["language"] for x in inventory)),
        original=[answered,total],deduplicated=[known,n],independent_evaluation=gate,
        reasons=["No independent unseen evaluation","Original role coverage below 70%","Security review outstanding",
                 "Deployment not accepted","Patch approval missing","D99 corpus and test breadth below target"],
        matrix=read("D99_MATRIX.json")["stats"],graph=read("D94_GRAPH.json"),
        external_outcomes=Counter(x[2] for x in tools))
    (ROOT/"D100_STATUS.json").write_text(json.dumps(summary,indent=2)+"\n")
    views=[]
    def add(title,note,headers,items):
        views.append(dict(title=title,note=note,columns=headers.split("|"),rows=[[str(x) if x is not None else "Unavailable" for x in row] for row in items]))
    add("Overview","Development results measure answer coverage. Accuracy remains unmeasured.","Measure|Observed|Scope",[
        ["Original cohort",percent(answered,total),f"{answered} / {total}"],
        ["Expanded cohort",percent(known,n),f"{known} / {n} unique operations"],
        ["Queue",len(queue),"Prioritised for review"],
        ["Generated matrix",1024,"64 typed direct answers, 192 alias abstentions, 768 controls"],
        ["Experimental alias analysis","Isolated","Developer fixtures only. Excluded from study results."],
        ["Calibration error",f'{calibration["before"]["ece"]:.4f} → {calibration["after"]["ece"]:.4f}',"Grouped synthetic pilot"],
        ["Accepted hints",calibration["hints"],"No production overrides"]])
    add("Repositories","One row per snapshot. Paramiko appears in two scopes. Failed attempts have no denominator.","Scope|Repository|Status|Answers|Sites",
        [[x["group"],"Private project" if x["repository"].lower().startswith("ratnesh") else x["repository"].replace("__","/"),x["status"],*[x[k] if x["status"]!="blocked_size_limit" else None for k in ("answered","sites")]] for x in replay])
    add("Crypto inventory","Unique operation sites grouped by scanner family. No inventory-only leads included.","Family|Operations",Counter(x["algorithm"] for x in inventory).most_common())
    groups=Counter(x["language"] for x in inventory)
    covered=Counter(x["language"] for x in inventory if x["evidence"]["role"]!="unknown")
    add("Role coverage","Same frozen input. Role answers have no independent correctness label.","Language|Answers|Sites|Coverage",[[k,covered[k],v,percent(covered[k],v)] for k,v in groups.most_common()])
    add("Dependency explorer","Synthetic observation graph. Service correlation cannot prove which call executed.","From|To",demo["observations"])
    add("Certificate inventory","X.509 source operations only. No live certificate or expiry data.","Family|Operation|Count",[[a,b,c] for (a,b),c in Counter((x["algorithm"],x["operation"]) for x in inventory if "509" in x["algorithm"]).items()])
    add("Migration readiness","Synthetic prerequisites. A sequenced task still needs review. Evidence identifiers are in the attached record.","Task|Layer|Owner|Status|Prerequisites",
        [[k,v["kind"],v["owner"],", ".join(v["blockers"]) or "Step "+str(demo["plan"]["order"].index(k)+1),", ".join(v["requires"]) or "None"] for k,v in demo["plan"]["tasks"].items()])
    add("Risk prioritisation","Simulated provider dependencies ranked by downstream task count. Confirm external issuers first.","Task|Impact|Blocker",
        [[k,v["impact"],", ".join(v["blockers"]) or "None"] for k,v in sorted(demo["plan"]["tasks"].items(),key=lambda p:-p[1]["impact"])])
    add("Unresolved evidence","Unknown roles require source review. No role inferred from algorithm alone.","Operation|Missing roles",Counter(x["operation"] for x in inventory if x["evidence"]["role"]=="unknown").most_common())
    add("Migration simulations","Local WSL microbenchmarks. Each measurement uses 20 samples. TLS is a separate configuration check.","Operation|Median µs|CPU µs",[[k,round(v["median_us"],2),round(v["cpu_us"],2)] for k,v in lab["benchmark"]["operations"].items()])
    add("Patch approvals","Detached signature fixture. No repository changes permitted.","Condition|Result",[[k,"Passed" if v else "Pending"] for k,v in lab["checks"].items()])
    add("Benchmark results","Candidate lines and overlap with PQMigrate on matching files. Partial rows are incomplete. No accuracy inference.","Tool|Repository|Status|Lines|Overlap",tools)
    names=["D93_REFRESH.json","D94_GRAPH.json","D99_MATRIX.json","D77_CALIBRATION.json","D80_REPLAY.csv","D90_LAB.json","D90_FIXTURE.diff","P30_DEMO.json","D100_STATUS.json","D99_AST.json","D79_INVENTORY.json"]
    add("Reports","Frozen local study files. Compare SHA-256 values to verify a copy.","File|SHA-256",[[f,digest(ROOT/f)] for f in names if (ROOT/f).exists()])
    add("Audit logs","Synthetic lifecycle only. A changed provider reopens the record.","UTC|Actor|State|Reason",[[x[k] for k in ("time","actor","state","reason")] for x in demo["history"]])
    add("System health","Snapshot replay health. This view does not poll running infrastructure.","Outcome|Snapshots",sorted(status.items()))
    snapshot=dict(views=views,id=demo["snapshot"],cards=[["Original cohort",percent(answered,total)],["Unresolved",str(n-known)],["Complete scans",str(status["matched"])+" / 57"],["Human approval","Pending"]],
        scope=demo["scope"],references=dict(layers=demo["matrix"],tasks=demo["plan"]["tasks"],source=demo["provenance"],aggregates=demo["events"],tls=lab["tls"],interop=lab["interop"],comparison=demo["comparison"]))
    Path("frontend/src/pages/evidence100.json").write_text(json.dumps(snapshot,ensure_ascii=True,indent=2)+"\n")
    body="<meta charset=utf-8><title>PQMigrate evidence</title><style>body{font:16px system-ui;background:#f8f4eb;color:#213d3a;margin:auto;max-width:1040px;padding:3rem}table{width:100%;text-align:left}th,td{padding:8px;border-bottom:1px solid #ccc}pre{white-space:pre-wrap;overflow-wrap:anywhere}</style><h1>PQMigrate · Development study</h1><p>Release on hold. No independent accuracy estimate.</p>"
    for v in views:
        body+="<h2>"+v["title"]+"</h2><p>"+v["note"]+"</p><table>"
        for row in [v["columns"]]+v["rows"]:body+="<tr>"+"".join("<td>"+html.escape(x)+"</td>" for x in row)+"</tr>"
        body+="</table>"
    (ROOT/"P30_OFFLINE.html").write_text(body+"<pre>"+html.escape(json.dumps(snapshot["references"],indent=2))+"</pre>",encoding="utf8")
    print(summary)

if __name__=="__main__":run()
