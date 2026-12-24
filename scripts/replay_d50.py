"""Replay frozen D42 sources with current worker. No target builds or network."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys


def replay(old):
    name = old.name
    batch = old.parent.name == "d42-batch"
    group = "d50-batch" if batch else "d50-after"
    out = Path("runtime") / group / name
    src = Path("runtime/d41-batch") / name / "source" if batch else Path("runtime/d41-input") / name / "repository"
    if not batch and name == "paramiko__paramiko":
        src = Path("../study44-workspace/repos") / name
    original = json.loads((old / "provenance.json").read_text("utf8"))
    meta = {k: original[k] for k in ("repository_url", "source_commit", "requested_ref") if k in original}
    out.mkdir(parents=True, exist_ok=False)
    meta_file = out / "pin.json"
    meta_file.write_text(json.dumps(meta), encoding="utf8")
    env = dict(os.environ, PRIVATE_ONLY="true", PQMIGRATE_CACHE_DIR=str(out.resolve()))
    env.pop("PQMIGRATE_CBOM_FILE", None)
    with (out / "worker.log").open("w") as stream:
        subprocess.run([sys.executable, "-X", "utf8", "worker/scan_runner.py", str(src),
                        str(out), str(meta_file)], stdout=stream, stderr=stream,
                       check=True, timeout=3600, env=env)
    actual = json.loads((out / "provenance.json").read_text("utf8"))
    if actual["source_files"] != original["source_files"]:
        raise ValueError(f"Source mismatch for {name}")
    print(group, name, "verified", flush=True)


if __name__ == "__main__":
    scopes = [p.parent for d in ("d42-batch", "d42-after")
              for p in Path("runtime", d).glob("*/report.json")]
    if len(scopes) != 20:
        raise SystemExit("Expected 20 D42 scopes")
    scopes.sort(key=lambda p: -(p / "provenance.json").stat().st_size)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(replay, scopes))
