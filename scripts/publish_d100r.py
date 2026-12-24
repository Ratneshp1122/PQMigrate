"""Build a separate D100R evidence view without rewriting historical study results."""
import csv,json,hashlib,sys,html,re
from pathlib import Path
from collections import Counter
from compare_d41 import save,sites,read
from export_role_replay import production_candidate
from replay_d100r import ROOT,BASE
sys.path.insert(0,str(Path.cwd()))
from lab100.packet import rows,percent,digest

def require(condition,reason):
    if not condition:raise ValueError(reason)

def publish():
    replay=rows("D100R_REPLAY.csv")
    fresh=rows("D100R_PUBLIC.csv")
    changes=rows("D100R_CHANGES.csv")
    original=[r for r in replay if r["group"]=="batch"]
    engines={r["engine"] for r in replay+fresh if r["engine"]}
    require(len(engines)==1 and len(replay)==57 and len(original)==11,"Mixed engines or missing results")
    engine=next(iter(engines))
    scores=[]
    def metric(label,subset,fixed=False):
        keys=("fixed","previous","current") if fixed else ("sites","before","answered")
        total,before,current=[sum(int(r[k]) for r in subset) for k in keys]
        scores.append(dict(label=label,total=total,before=before,answered=current,revision=""))
        return current,total
    answer,total=metric("Original 11 repositories",original,True)
    require(total==623 and scores[0]["before"]==314,"Fixed set changed")
    for repo,label in [("bcgit__bc-java","Bouncy Castle"),("hashicorp__vault","Vault")]:
        entry,=[x for x in replay if x["repository"]==repo]
        if label=="Bouncy Castle":metric(label+" · original sites",[entry],True)
        metric(label+" · all linked",[entry])
        group=entry["group"]
        old,new=[sites(read(p/repo/"report.json")) for p in (Path("runtime/d70s-"+group),BASE/group)]
        scope=[k for k in old if production_candidate(k[0])]
        first,second=[sum(t[k]["role"]!="unknown" for k in scope) for t in (old,new)]
        scores.append(dict(label=label+" · production candidates",total=len(scope),before=first,answered=second,revision=""))
    lookup={}
    support=[]
    evidence_counts=Counter()
    for r in changes:
        k=(r["group"],r["repository"],r["path"],int(r["line"]),int(r["column"]),r["primitive"],r["operation"])
        require(k not in lookup and r["old"]=="unknown","Duplicate or changed baseline")
        lookup[k]=r
        folder={"batch":"d41-batch","extra":"d70-input","after":"d41-input"}[k[0]]
        src=Path("runtime")/folder/k[1]/("source" if k[0]=="batch" else "repository")/k[2]
        lines=src.read_text("utf8").splitlines()
        proof=r["proof"].split("; inferred from ")[-1]
        cited=list(map(int,re.findall(r"(?:at line |at lines |, )(\d+)",proof)))
        require(cited and all(1<=i<=len(lines) for i in cited),str(k))
        source=lines[k[3]-1]
        if r["operation"]=="generate":require("generateKeyPair" in source or "genKeyPair" in source,str(k))
        if r["operation"]=="parse":require("x509.Parse" in source,str(k))
        if r["operation"] in ("encrypt","decrypt"):require("doFinal" in source,str(k))
        if "round trip" in proof:
            require(len(cited)==3 and all("doFinal" in lines[i-1] for i in cited[:2]),str(k))
        else:
            label=proof.split(" at line ")[0].split(" -> ")[-1].split(".")[-1].split(" ")[0]
            if label not in lines[cited[0]-1]:
                # Evidence anchors the start of a possibly multiline builder chain.
                from tree_sitter import Parser,Language
                import tree_sitter_java
                root=Parser(Language(tree_sitter_java.language())).parse(src.read_bytes()).root_node
                stack=[root]
                while stack:
                    node=stack.pop()
                    if node.start_point.row+1==cited[0] and node.type=="method_invocation" and node.child_by_field_name("name").text.decode()==label:
                        break
                    stack.extend(node.named_children)
                else:raise ValueError((label,k,cited))
        scope="production_candidate" if production_candidate(k[2]) else "test_or_other_excluded"
        evidence_counts[scope]+=1
        support.append(dict(**r,scope=scope,source_sha256=digest(src),lines_checked=",".join(map(str,cited)),status="source_location_checked",human_review="pending"))
    assets=[json.loads(line) for line in Path("runtime/d75/industry-v1/assets.jsonl").read_bytes().splitlines()]
    remaining=[]
    applied=0
    for x in assets:
        group=x["scope"].split("/")[0]
        key=group,x["repository"],x["path"],x["line"],x["column"],x["algorithm"],x["operation"]
        if key in lookup:
            require(x["evidence"]["role"]=="unknown","Prior answer overwritten")
            x["evidence"]["role"]=lookup[key]["new"]
            applied+=1
        if x["evidence"]["role"]=="unknown":
            remaining.append({k:x[k] for k in ("id","repository","path","line","column","algorithm","operation")})
    require(applied==len(lookup),"Unaccounted gains")
    require(len(remaining)+applied==450,"Denominator mismatch")
    save(ROOT/"D100R_AUDIT.csv",support)
    save(ROOT/"D100R_REMAINING.csv",remaining)
    audit=dict(total=len(support),supported=len(support),pending=len(support))
    replay_data=dict(rows=scores,audit=audit,engine=engine)
    Path("frontend/src/roleReplay.json").write_text(json.dumps(replay_data,indent=2)+"\n")
    existing={r["repository"].replace("__","/").lower() for r in replay if r["status"]!="blocked_size_limit"}
    new={r["repository"].lower() for r in fresh if r["status"] in ("partial","complete")}
    require(not existing&new,"Repository overlap")
    complete={r["repository"].lower() for r in fresh if r["status"]=="complete"}|{r["repository"].replace("__","/").lower() for r in replay if r["status"]=="matched"}
    covered_repos={r["repository"].lower().replace("__","/") for r in replay+fresh if int(r["sites"] or 0)>0}
    report=dict(repositories_with_sites=len(covered_repos),release="HOLD",engine=engine,original=scores[0],segment=scores,unique_development_sites=len(assets),
        answered=len(assets)-len(remaining),unresolved=len(remaining),new_evidence=evidence_counts,
        original_attempts=Counter(r["status"] for r in replay),development_extension=Counter(r["status"] for r in fresh),
        distinct_with_reports=len(existing|new),distinct_complete=len(complete),independent_unseen_cases=0,
        independent_precision=None,independent_recall=None,false_advice_rate=None,coverage_pass=answer/total>=.70)
    (ROOT/"D100R_STATUS.json").write_text(json.dumps(report,indent=2)+"\n")
    viewfile=Path("frontend/src/pages/evidence100.json")
    data=read(viewfile)
    data["cards"]=[["Original cohort",percent(answer,total)],["Unresolved",str(len(remaining))],["Complete repositories",str(len(complete))],["Human review","Pending"]]
    views={v["title"]:v for v in data["views"]}
    v=views["Overview"]
    v["rows"]=[[s["label"],percent(s["answered"],s["total"]),f'{s["answered"]} / {s["total"]} · previously {s["before"]}'] for s in scores]
    v["rows"]+=[["Expanded frozen pool",percent(report["answered"],len(assets)),str(report["answered"])+" / 2372"],["New answers",str(len(support)),"Automated checks only"],["Production candidates gained",str(evidence_counts["production_candidate"]),"Path heuristic"],["New repositories with reports",str(len(new)),"Separate development extension"],["Repositories with sites",str(len(covered_repos)),"Across frozen and extension pools"],["Adjudicated unseen cases","0","Accuracy unavailable"]]
    v["note"]="D100R · Fixed set of 623 operations. "+str(answer-314)+" additional roles. "+str(evidence_counts["production_candidate"])+" gains on production-candidate paths. Independent accuracy remains unmeasured."
    views["Repositories"]["rows"]=[[r["group"],"Private project" if r["repository"].lower().startswith("ratnesh") else r["repository"].replace("__","/"),r["status"],r["answered"] if r["engine"] else "—",r["sites"] if r["engine"] else "—"] for r in replay]+[["extension",r["repository"],r["status"],r["answers"] or "—",r["sites"] or "—"] for r in fresh]
    groups=Counter(x["language"] for x in assets)
    counts=Counter(x["language"] for x in assets if x["evidence"]["role"]!="unknown")
    views["Role coverage"]["rows"]=[[k,str(counts[k]),str(n),percent(counts[k],n)] for k,n in groups.most_common()]
    views["Unresolved evidence"]["rows"]=[[k,str(n)] for k,n in Counter(x["operation"] for x in remaining).most_common()]
    views["System health"]["rows"]=[[label+" · "+k,str(n)] for label,source in [("Frozen",report["original_attempts"]),("Extension",report["development_extension"])] for k,n in source.items()]
    views["Crypto inventory"]["note"]="Frozen pool only. Extension counts are in Repositories."
    views["Repositories"]["note"]="The original replay includes Paramiko twice. Development extension results are separate. A completed scan can have zero eligible sites."
    views["Role coverage"]["note"]="2,372 deduplicated development operations. Extension excluded. Coverage measures answers, not correctness."
    views["Benchmark results"]["note"]="Historical D79 and D99 inventory lines. Tool failures are unavailable. Role changes do not change inventory lines."
    data["references"]["scanner"]=report
    data["scope"]="D100R public development replay. Configuration, runtime and lifecycle examples remain synthetic. Independent review is pending."
    names=["D100R_STATUS.json","D100R_REPLAY.csv","D100R_AUDIT.csv","D100R_PUBLIC.csv","D100R_REMAINING.csv","D100R_GNN.json","D100R_OMISSIONS.json","D90_LAB.json","P30_DEMO.json","D99_AST.json","D79_INVENTORY.json"]
    views["Reports"]["rows"]=[[f,digest(ROOT/f)] for f in names]
    data["id"]=hashlib.sha256(json.dumps(views["Reports"]["rows"]).encode()).hexdigest()
    viewfile.write_text(json.dumps(data,ensure_ascii=True,indent=2)+"\n")
    title="PQMigrate · D100R role coverage"
    body=(ROOT/"P30_OFFLINE.html").read_text("utf8").split("<h1>")[0]+"<h1>"+title+"</h1><p>"+data["scope"]+"</p>"
    for v in data["views"]:
        body+="<h2>"+html.escape(v["title"])+"</h2><p>"+html.escape(v["note"])+"</p><table>"
        for row in [v["columns"]]+v["rows"]:body+="<tr>"+"".join("<td>"+html.escape(str(x))+"</td>" for x in row)+"</tr>"
        body+="</table>"
    (ROOT/"D100R_OFFLINE.html").write_text(body+"<pre>"+html.escape(json.dumps(data["references"],indent=2))+"</pre>",encoding="utf8")
    print(report)

if __name__=="__main__":publish()
