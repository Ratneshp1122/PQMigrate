"""Archive misses and unsupported answers without modifying the blinded labels."""
import json
from pathlib import Path
from collections import Counter


def triage(rows):
    for row in rows:
        if row['operation']=='none':
            continue
        if not any(op==row['operation'] for op,_ in row['predictions']):
            yield row['path'], "missing call"
        elif row['role']=='unknown' and any(role!='unknown' for _,role in row['predictions']):
            yield row['path'], "excess role answer"


if __name__ == '__main__':
    directory=Path("docs/research/study44")
    results=list(triage(json.loads((directory/"D49_BLIND.json").read_text())["targets"]))
    (directory/"D51_REVIEW.json").write_text(json.dumps(results,indent=2)+"\n")
    print(Counter(Path(p).suffix for p,_ in results))
