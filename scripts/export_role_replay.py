"""Export only aggregate measurements after the paired replay gate."""
import csv
import json
from pathlib import Path

study = Path("docs/research/study44")


def read(version):
    with (study/f"D{version}_REPLAY.csv").open(encoding="utf8") as stream:
        return {(r["group"],r["repository"]): r for r in csv.DictReader(stream)}


def production_candidate(path):
    """Exclude obvious non-production paths without claiming runtime reachability."""
    p=Path(path.lower())
    excluded={"test","tests","testing","testdata","test-d","bench","benches","benchmarks",
              "fixtures","fixture","examples","example","samples","demo","mocks","fuzz","vendor",
              "integration","integrationtests","testutil","testutils","testhelpers","test_helpers"}
    if any(x in excluded for x in p.parts):
        return False
    return not (p.stem.endswith(("_test","test","tests","example",".spec","_bench","_mock"))
                or p.stem.startswith(("test_","mock_","example_","testing","testutil","benchmark"))
                or ".test." in p.name)


def segmented(keys):
    from compare_d41 import read as report, sites
    result=[]
    for group,name in keys:
        snapshots=[sites(report(Path(f"runtime/d{v}-{group}")/name/"report.json")) for v in ("70r","70s")]
        if snapshots[0].keys()!=snapshots[1].keys():
            raise ValueError("Site mismatch")
        for bucket in (True,False):
            group_keys=[k for k in snapshots[0] if production_candidate(k[0])==bucket]
            old,new=[sum(r[k]["role"]!="unknown" for k in group_keys) for r in snapshots]
            result.append(dict(group=group,repository=name,scope="candidate" if bucket else "excluded",
                               total=len(group_keys),before=old,answered=new,gain=new-old))
    with (study/"D70s_PATH_SPLIT.csv").open("w",encoding="utf8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=result[0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(result)
    return result


def generate():
    prev,now=read("70r"),read("70s")
    if prev.keys()!=now.keys() or len(now)!=20 or len({r["engine"] for r in now.values()})!=1:
        raise ValueError("Incomplete replay")
    for key,r in now.items():
        for field in ("commit","snapshot","fixed_sites","sites"):
            if r[field]!=prev[key][field]:
                raise ValueError((key,field))
        if any(int(r[x]) for x in ("lost","removed","added")):
            raise ValueError((key,"site drift"))
    batch=[key for key in now if key[0]=="batch"]
    bc=[("batch","bcgit__bc-java")]
    vault=[("after","hashicorp__vault")]
    def metric(label, keys, fixed=False):
        numerator,denominator=("fixed_answers","fixed_sites") if fixed else ("answers","sites")
        total=sum(int(now[k][denominator]) for k in keys)
        before=sum(int(prev[k][numerator]) for k in keys)
        answered=sum(int(now[k][numerator]) for k in keys)
        return dict(label=label,total=total,before=before,answered=answered,
                    revision=now[keys[0]]["commit"][:10] if len(keys)==1 else "")
    rows=[metric("Original 11 repositories",batch,True),
          metric("Bouncy Castle · original sites",bc,True),
          metric("Bouncy Castle · all linked",bc),
          metric("Vault · separate scan",vault)]
    if rows[0]["total"]!=623 or len(batch)!=11:
        raise ValueError("Original cohort changed")
    segments=segmented(now)
    for key,label in [(bc[0],"Bouncy Castle"),(vault[0],"Vault")]:
        r=next(item for item in segments if (item["group"],item["repository"])==key and item["scope"]=="candidate")
        if r["total"]:
            rows.append(dict(label=label+" · production candidates",revision=now[key]["commit"][:10],
                             **{k:r[k] for k in ("total","answered","before")}))
    with (study/"D70s_EVIDENCE_102.csv").open(encoding="utf8") as stream:
        audit=list(csv.DictReader(stream))
    supported=sum(x["status"]=="evidence_supported" for x in audit)
    if len(audit)!=102:
        raise ValueError("Unfinished source audit")
    out=dict(engine=next(iter(now.values()))["engine"],rows=rows,audit=dict(total=len(audit),supported=supported,
            pending=len(audit)-supported))
    Path("frontend/src/roleReplay.json").write_text(json.dumps(out,indent=2)+"\n","utf8")
    print(out)


if __name__=="__main__":
    generate()
