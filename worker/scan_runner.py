"""Run the existing engine in a disposable source snapshot; emit real NDJSON progress.

No target imports, dependency installation, build scripts, or target execution.
The parent worker supplies approved snapshots or isolated public-repository acquisitions.
"""
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import tempfile
from contextlib import closing
import subprocess
import sys
import time
import importlib.metadata

ROOT = Path(__file__).resolve().parents[1]
# The engine uses its historical package name; do not depend on a folder/junction name.
spec = importlib.util.spec_from_file_location("pqc_migration_tool", ROOT / "__init__.py", submodule_search_locations=[str(ROOT)])
pkg = importlib.util.module_from_spec(spec)
sys.modules["pqc_migration_tool"] = pkg
spec.loader.exec_module(pkg)

from pqc_migration_tool.scanner.python_scanner import scan_directory, iter_python_files
from pqc_migration_tool.scanner.go_scanner import scan_go_directory
from pqc_migration_tool.scanner.gitignore import ALWAYS_IGNORE_DIRS
from pqc_migration_tool.scanner.progress import ScanStats
from pqc_migration_tool.risk.scorer import score_system
from pqc_migration_tool.report.generator import build_project_report
from pqc_migration_tool.exporters import build_sarif, build_cbom, validate_export


from pqc_migration_tool.scanner.platform_calls import scan_platforms
from pqc_migration_tool.scanner.observation_cache import ObservationCache
from pqc_migration_tool.worker.inventory import assess, evidence_graph


def emit(stage, files=0, findings=0):
    print(json.dumps({"stage": stage, "files": files, "findings": findings}), flush=True)


def snapshot(source: Path, dest: Path, max_files=10000, max_bytes=100_000_000):
    """Copy a bounded tree without following symlinks; hash the exact acquired bytes."""
    source = source.resolve(strict=True)
    if not source.is_dir():
        raise ValueError("Approved source must be a directory")
    inventory, size = [], 0
    dest.mkdir(parents=True, exist_ok=False)
    for current, dirs, files in os.walk(source, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in ALWAYS_IGNORE_DIRS and not (Path(current) / d).is_symlink())
        for name in sorted(files):
            path = Path(current) / name
            if path.is_symlink() or not path.is_file():
                continue
            # Keep source/configuration files; never copy arbitrary executables or giant blobs.
            if path.suffix not in {".py", ".go", ".java", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".rs", ".kt", ".c", ".cpp", ".h", ".cs", ".rb", ".php", ".swift", ".dart", ".cc", ".cxx", ".hpp", ".csproj", ".cfg", ".json", ".yaml", ".yml", ".toml", ".txt", ".conf", ".crt", ".mod", ".sum", ".md"} and name not in {"Gemfile.lock","poetry.lock","composer.lock","yarn.lock","build.gradle","build.gradle.kts",".gitignore", "pom.xml", "Pipfile.lock", "Cargo.lock"}:
                continue
            if path.stat().st_size > 2_000_000:
                raise ValueError("Snapshot file exceeds 2 MB acquisition limit")
            data = path.read_bytes()
            if path.suffix in {".conf",".crt"} and (b"PRIVATE KEY" in data or
                    (path.suffix == ".crt" and b"-----BEGIN CERTIFICATE-----" not in data)):
                continue
            size += len(data)
            if len(inventory) >= max_files or size > max_bytes:
                raise ValueError("Snapshot acquisition limit exceeded")
            rel = path.relative_to(source)
            target = dest / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            inventory.append({"path": rel.as_posix(), "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)})
    digest = hashlib.sha256(json.dumps(inventory, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {"snapshot_sha256": digest, "source_files": inventory, "snapshot_bytes": size,
            "scope": "bounded source/configuration snapshot; symlinks and scanner-excluded directories omitted"}


class Progress:
    def __init__(self):
        self.files = 0
        self.findings = 0
        self.last = 0.0

    def update(self, _path, new_findings=0):
        self.files += 1
        self.findings += new_findings
        now = time.monotonic()
        if now - self.last > 0.2:
            emit("ANALYSING", self.files, self.findings)
            self.last = now


def run(source: Path, output: Path, acquisition=None):
    if os.environ.get("PRIVATE_ONLY") == "true":
        with tempfile.TemporaryDirectory(prefix="pqmigrate-") as folder:
            return _run(source, output, acquisition, Path(folder)/"source", True)
    return _run(source, output, acquisition, output/"source", False)


def _run(source, output, acquisition, tree, private):
    output.mkdir(parents=True, exist_ok=True)
    emit("ACQUIRING")
    provenance = snapshot(source, tree)
    if acquisition:
        provenance.update(json.loads(Path(acquisition).read_text(encoding='utf-8')))
    try:
        result = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, timeout=5)
        provenance["analyzer_git_head"] = result.stdout.strip() if result.returncode == 0 else None
        dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=normal"], cwd=ROOT, capture_output=True, text=True, timeout=10)
        provenance["analyzer_worktree_dirty"] = bool(dirty.stdout.strip()) if dirty.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        provenance["analyzer_git_head"] = None
        provenance["analyzer_worktree_dirty"] = None
    # Bind this run to actual engine bytes as well as its reported Git HEAD.
    engine_files = sorted(p for folder in ("scanner", "resolver", "mapper", "risk", "report", "schema", "exporters", "knowledge", "worker")
                          for p in (ROOT / folder).rglob("*") if p.is_file() and p.suffix in {".py", ".yaml", ".yml", ".json"})
    provenance["analyzer_tree_sha256"] = hashlib.sha256("\n".join(
        p.relative_to(ROOT).as_posix() + ":" + hashlib.sha256(p.read_bytes()).hexdigest() for p in engine_files).encode()).hexdigest()
    progress, stats = Progress(), ScanStats()
    emit("ANALYSING")
    cache_root = Path(os.environ.get("PQMIGRATE_CACHE_DIR", output.parent))
    engine = provenance["analyzer_tree_sha256"] + str(sys.version_info) + str([
        importlib.metadata.version(package) for package in ("tree-sitter","tree-sitter-go")])
    with closing(sqlite3.connect(cache_root/"observations.sqlite", timeout=15)) as db:
        local = ObservationCache(tree, provenance["source_files"], engine, db)
        findings = scan_directory(str(tree), progress=progress, stats=stats, cache=local)
        findings += scan_go_directory(str(tree), progress=progress, cache=local)
        local.flush()
        provenance["local_cache_hits"] = local.hits
    errors = []
    versions = [importlib.metadata.version(name) for name in
                ("tree-sitter", "tree-sitter-java", "tree-sitter-javascript","tree-sitter-typescript","tree-sitter-rust")]
    cache = Path(os.environ.get("PQMIGRATE_CACHE_DIR", output.parent)) / "platform-cache.sqlite"
    additional, hits = scan_platforms(tree, provenance["source_files"], progress,
        provenance["analyzer_tree_sha256"] + str(versions), cache, errors, provenance.setdefault('parser_recoveries', []))
    from pqc_migration_tool.scanner.go_jose_evidence import refine as refine_jose
    refine_jose(findings)
    findings.extend(additional)
    provenance["platform_cache_hits"] = hits
    from pqc_migration_tool.worker.language_inventory import inventory, RULES
    extended = inventory(tree,provenance["source_files"],progress,errors)
    unsupported=sorted({Path(item['path']).suffix for item in provenance['source_files']
        if Path(item['path']).suffix not in RULES and Path(item['path']).suffix in {'.kt','.c','.cpp','.h','.cs','.rb','.php'}})
    if unsupported:
        errors.append('Out-of-scope source languages: '+', '.join(unsupported)+'. Current built-in semantic analysis covers supported Python, Go, Java, JavaScript, TypeScript and Rust patterns.')
    if progress.files==0 and extended["files"]:
        errors.append("Out-of-scope for semantic analysis (inventory only): "+", ".join(sorted({Path(i["path"]).suffix for i in provenance["source_files"] if Path(i["path"]).suffix in RULES})))
    if progress.files==0:
        errors.append('No supported Python, Go, Java or JavaScript source files were analyzed. This result does not establish absence of cryptography.')
    # The legacy Python scanner returns [] for syntax failures. Surface these explicitly.
    for path in iter_python_files(str(tree)):
        try:
            ast.parse(Path(path).read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeError, OSError) as exc:
            errors.append(f"{Path(path).relative_to(tree).as_posix()}: {type(exc).__name__}")
    emit("PLANNING", progress.files, len(findings))
    report = build_project_report(score_system(str(tree), findings, progress.files)).to_dict()
    report["project_name"] = source.name
    if provenance.get('repository_url'):
        report['project_name']=provenance['repository_url'].rsplit('/',1)[-1].removesuffix('.git')
    report["source_commit"] = provenance.get('source_commit')
    from pqc_migration_tool.scanner.consumer150 import review_hints
    report["consumer_hints"] = review_hints(tree,provenance["source_files"])
    report["language_inventory"] = extended
    report["errors"] = errors
    report["skipped_files"] = stats.files_skipped
    for record in report["records"]:
        finding = record["finding"]
        location = finding["location"]
        path = Path(location["file_path"])
        rel = path.relative_to(tree).as_posix()
        location["file_path"] = rel
        raw = path.read_bytes()
        # Persist a bounded source excerpt with its source hash; no runtime filesystem endpoint.
        lines = raw.decode("utf-8", errors="replace").splitlines()
        line = location["line_number"]
        start = max(1, line - 3)
        record["source_evidence"] = {"file_sha256": hashlib.sha256(raw).hexdigest(), "start_line": start,
            "lines": lines[start - 1:line + 3]}
        if private:
            record["source_evidence"]["lines"] = []
            location["context_snippet"] = ""
        trace = (record.get("plan") or {}).get("decision_trace")
        if trace:
            trace["source_ref"]["file_path"] = rel
            trace["source_ref"]["source_commit"] = provenance.get('source_commit')
    from pqc_migration_tool.worker.operation_ir import normalize
    from pqc_migration_tool.mapper.advisory import evaluate
    for record in report["records"]:
        f = record["finding"]
        if f["detection_type"] == "linked_operation" and f["operation"] != "configure":
            record["migration_review"] = evaluate(f)
    report["role_coverage"] = normalize(report["records"])
    report["evidence_graph"] = evidence_graph(tree, provenance["source_files"], report["records"], errors)
    metadata_file=os.environ.get("PQMIGRATE_KEY_METADATA")
    if metadata_file:
        from pqc_migration_tool.worker.cloud_metadata import metadata
        report["evidence_graph"].extend(metadata(metadata_file))
    external = os.environ.get("PQMIGRATE_CBOM_FILE")
    if external:
        from pqc_migration_tool.worker.cbom_import import projection
        report["external_inventory"] = projection(external, report["evidence_graph"])
    context = json.loads(os.environ.get("PQMIGRATE_BUSINESS_CONTEXT", "{}"))
    report["business_review"] = assess(report["records"], context)
    emit("REPORTING", progress.files, len(findings))
    exports = {"sarif": build_sarif(report), "cbom": build_cbom(report)}
    for fmt, document in exports.items():
        validate_export(document, fmt)
        (output / f"report.{fmt}.json").write_text(json.dumps(document, indent=2), encoding="utf-8")
    # source_evidence is an explicit dashboard extension; inference fields are untouched.
    (output / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    (output / "provenance.json").write_text(json.dumps(provenance, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve(strict=True), Path(sys.argv[2]).resolve(),sys.argv[3] if len(sys.argv)>3 else None)
