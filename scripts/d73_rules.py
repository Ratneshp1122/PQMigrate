from pathlib import Path
import sys
sys.path.insert(0,".")
from worker import scan_runner
from pqc_migration_tool.resolver.context_inference import infer_rsa_usage
from research75.dataset import load, OUT, freeze, canonical
labels={x["id"]:infer_rsa_usage(x["source"],x["id"]+".py").role.value for x in load("synthetic") if x["accounting"]=="evaluated"}
freeze(OUT,{"deterministic.json":canonical(labels)})
print(len(labels))
