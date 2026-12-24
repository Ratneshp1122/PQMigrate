"""Cache file-local observations only. Directory resolution always runs afresh."""
from dataclasses import asdict
from pathlib import Path
import json
from .patterns import Family, Pattern, Risk
from .python_scanner import Finding
from ..resolver.context_inference import InferenceResult
from ..schema.models import ConfidenceLevel, CryptoOperation, CryptoRole, ProtocolContext


def restore(path, row):
    pattern = row.pop("pattern")
    pattern.update(family=Family(pattern["family"]), risk=Risk(pattern["risk"]))
    detail = row.pop("inference")
    if detail:
        detail.update(role=CryptoRole(detail["role"]), operation=CryptoOperation(detail["operation"]),
                      protocol_context=ProtocolContext(detail["protocol_context"]),
                      confidence=ConfidenceLevel(detail["confidence"]))
    return Finding(filepath=path, pattern=Pattern(**pattern),
                   inference=InferenceResult(**detail) if detail else None, **row)


class ObservationCache:
    def __init__(self, tree, inventory, engine, db):
        self.tree = tree
        self.keys = {item["path"]: engine + ":" + item["sha256"] for item in inventory}
        self.db = db
        self.pending = []
        db.execute("CREATE TABLE IF NOT EXISTS local_calls (key TEXT PRIMARY KEY, data TEXT)")
        self.hits = {".go": 0, ".py": 0}

    def read(self, path, scanner):
        rel = Path(path).relative_to(self.tree).as_posix()
        key = self.keys[rel] + ":" + rel
        cached = self.db.execute("SELECT data FROM local_calls WHERE key=?", (key,)).fetchone()
        if cached:
            result = [restore(path, row) for row in json.loads(cached[0])]
            self.hits[Path(path).suffix] += 1
            return result
        result = scanner(path)
        rows = [asdict(f) for f in result]
        for row in rows:
            del row["filepath"]
        self.pending.append((key, json.dumps(rows)))
        if len(self.pending) >= 128:
            self.flush()
        return result

    def flush(self):
        if self.pending:
            with self.db:
                self.db.executemany("INSERT OR IGNORE INTO local_calls VALUES (?,?)", self.pending)
            self.pending.clear()
