"""Benchmark read-only inventory traversal, separately from migration prerequisites."""
from pathlib import Path
import time,statistics,json,networkx as nx

def run():
    graph=nx.DiGraph()
    records=[json.loads(line) for line in Path("runtime/d75/industry-v1/assets.jsonl").read_bytes().splitlines()]
    for x in records:
        graph.add_edge(("repository",x["repository"]),("file",x["repository"],x["path"]))
        graph.add_edge(("file",x["repository"],x["path"]),("asset",x["id"]))
        graph.add_edge(("asset",x["id"]),("family",x["algorithm"]))
    times=[]
    families=[x for x in graph if x[0]=="family"]
    for family in families:
        expected={x["id"] for x in records if x["algorithm"]==family[1]}
        for _ in range(10):
            start=time.perf_counter_ns()
            found=nx.ancestors(graph,family)
            times.append(time.perf_counter_ns()-start)
            if {n[1] for n in found if n[0]=="asset"}!=expected:raise ValueError("Traversal mismatch")
    report=dict(scope="Static inventory paths only. No production load or service-level inference.",
                nodes=len(graph),edges=graph.size(),families=len(families),queries=len(times),
                median_us=statistics.median(times)/1000,p95_us=statistics.quantiles(times,n=20)[-1]/1000,
                worst_us=max(times)/1000,engine="networkx "+nx.__version__)
    Path("docs/research/study44/D94_GRAPH.json").write_text(json.dumps(report,indent=2))
    print(report)
if __name__=="__main__":run()
