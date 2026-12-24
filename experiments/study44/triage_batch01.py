"""Summarize preserved calls and inventory leads from the pinned Batch 1 scopes."""

import ast
import csv
import hashlib
import json
import re
import tokenize
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "review-artifacts" / "study44"
SCOPES = ROOT.parent / "study44-workspace" / "scopes"
OUT = EVIDENCE / "batch01-triage"

PATTERNS = {
    "Java": re.compile(r"^\s*import\s+(?:static\s+)?(?:java\.security|javax\.crypto|org\.bouncycastle)\.[\w.*]+\s*;"),
    "JavaScript/TypeScript": re.compile(
        r"""\b(?:from\s*|import\s*\(\s*|require\s*\(\s*|import\s+)['"](?:node:)?crypto['"]"""
        r"|\b(?:crypto\.subtle|globalThis\.crypto)\b"
    ),
    "Rust": re.compile(
        r"^\s*(?:(?:pub\s+)?use\s+|extern\s+crate\s+)(?:ring|aws_lc_rs|rustls|webpki|openssl|rsa|p256|p384|ed25519_dalek)\b"
    ),
}
SUFFIXES = {"Java": {".java"}, "JavaScript/TypeScript": {".js", ".jsx", ".ts", ".tsx"}, "Rust": {".rs"}}


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_csv(name, rows):
    with (OUT / name).open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def exit_codes(name):
    path = OUT / name
    if not path.is_file():
        return {}
    rows = re.findall(r"^([\w.-]+__[\w.-]+)\t(\d+)$", path.read_text(encoding="utf-8", errors="replace"), re.M)
    return {slug: int(code) for slug, code in rows}


def engine_status(slug, engine, exits, fallback):
    if slug not in exits:
        return fallback
    code = exits[slug]
    if code == 124:
        return "timeout"
    if code:
        return f"exit_{code}"
    try:
        report = load(OUT / f"{slug}-{engine}.json")
    except (ValueError, OSError):
        return "invalid_report"
    return "report_with_errors" if isinstance(report, dict) and report.get("errors") else "report_produced"


def engine_artifact(slug, engine, logs):
    for log in logs:
        exits = exit_codes(log)
        if slug not in exits:
            continue
        path = (OUT / log).parent / f"{slug}-{engine}.json"
        code = exits[slug]
        accepted = {0, 1} if engine == "cryptoscan" else {0}
        if code in accepted and path.is_file():
            return path
    return None


def hit_lines(report, filename_key, line_key, slug):
    lines = set()
    for row in report:
        pieces = row[filename_key].replace("\\", "/").split(f"/scopes/{slug}/", 1)
        if len(pieces) == 2:
            line = row["start"]["line"] if line_key == "start" else row[line_key]
            lines.add((pieces[1], line))
    return lines


def parenthesized_call(calls, source_lines, start, ends):
    def interval(first, last):
        line, col = first
        end_line, end_col = last
        if line == end_line:
            return source_lines[line - 1][col:end_col]
        return b"".join([source_lines[line - 1][col:], *source_lines[line:end_line - 1], source_lines[end_line - 1][:end_col]])

    matches = []
    for node in calls:
        if not isinstance(node.func, ast.Attribute) or node.func.attr not in {"sign", "verify", "encrypt", "decrypt"}:
            continue
        inner_start, inner_end = (node.lineno, node.col_offset), (node.end_lineno, node.end_col_offset)
        if not start < inner_start:
            continue
        for end in ends:
            if not inner_end < end:
                continue
            before, after = interval(start, inner_start), interval(inner_end, end)
            if (re.fullmatch(rb"[\s(]+", before) and re.fullmatch(rb"[\s)]+", after)
                    and 0 < before.count(b"(") == after.count(b")")):
                matches.append(node)
                break
    return matches


def main():
    with (OUT / "comparison-ledger.csv").open(newline="", encoding="utf-8-sig") as stream:
        queue = [row for row in csv.DictReader(stream) if row["path"].endswith(".py")]
    grouped = defaultdict(list)
    for row in queue:
        grouped[row["repository"]].append(row)

    python_rows, leads, statuses = [], [], []
    semgrep_exits = exit_codes("semgrep-multilingual-run.log")
    cryptoscan_exits = exit_codes("cryptoscan-run.log") | exit_codes("cryptoscan-verified-run.log")
    semgrep_logs = ["staged-engine-output/semgrep-staged-run.log", "semgrep-multilingual-run.log"]
    crypto_logs = ["staged-engine-output/cryptoscan-staged-run.log", "cryptoscan-final-run.log"]
    cryptoscan_exits.update(exit_codes("cryptoscan-final-run.log"))
    for repo in load(EVIDENCE / "batch01-initial" / "summary.json"):
        name, commit, language = (repo[k] for k in ("repository", "commit", "language"))
        slug = name.replace("/", "__")
        ledger = load(EVIDENCE / "batch01-initial" / slug / "file-ledger.json")
        hashes = {entry["path"]: entry["sha256"] for entry in ledger if entry["included"]}
        tests = {entry["path"] for entry in ledger if entry["test_or_example"]}
        scope = SCOPES / slug

        def verified(path):
            source = scope / path
            if hashlib.sha256(source.read_bytes()).hexdigest() != hashes[path]:
                raise ValueError(f"Source drift for {name}: {path}")
            return source

        calls_by_path = {}
        source_lines = {}
        errors_by_path = {}
        spans = defaultdict(set)
        if grouped[name]:
            raw_semgrep = load(EVIDENCE / "batch01-initial" / slug / "semgrep.stdout")
            for hit in raw_semgrep["results"]:
                relative = hit["path"].split(f"/scopes/{slug}/", 1)[1]
                start, end = hit["start"], hit["end"]
                spans[relative, start["line"], start["col"], hit["check_id"]].add(
                    (end["line"], end["col"] - 1)
                )
        for row in grouped[name]:
            path = row["path"]
            if path not in calls_by_path and path not in errors_by_path:
                source = verified(path)
                try:
                    with tokenize.open(source) as stream:
                        text = stream.read()
                    tree = ast.parse(text, filename=path)
                except (SyntaxError, UnicodeError) as error:
                    errors_by_path[path] = str(error)
                else:
                    calls_by_path[path] = [node for node in ast.walk(tree) if isinstance(node, ast.Call)]
                    source_lines[path] = text.encode("utf-8").splitlines(keepends=True)
            line = int(row["line"])
            column = int(row["column"]) - 1
            ends = spans[path, line, column + 1, row["rule"]]
            calls = [
                n for n in calls_by_path.get(path, [])
                if (n.lineno, n.col_offset) == (line, column)
                and (n.end_lineno, n.end_col_offset) in ends
            ]
            parenthesized = False
            if not calls and path in source_lines:
                calls = parenthesized_call(calls_by_path[path], source_lines[path], (line, column), ends)
                parenthesized = len(calls) == 1
            state = (
                "parse_error" if path in errors_by_path else
                "parenthesized_call_anchor" if parenthesized else
                "exact_call_anchor" if len(calls) == 1 else "anchor_needs_review"
            )
            callee = calls[0].func if len(calls) == 1 else None
            python_rows.append({
                "repository": name, "commit": commit, "path": path, "line": line,
                "column": column + 1, "rule": row["rule"], "anchor_status": state,
                "ast_call_line": calls[0].lineno if len(calls) == 1 else "",
                "ast_call_column": calls[0].col_offset + 1 if len(calls) == 1 else "",
                "callee": ast.unparse(callee) if callee else "",
                "test_or_example_path": path in tests,
                "source_url": row["source_url"], "semantic_status": "pending_source_review",
                "parse_error": errors_by_path.get(path, ""),
            })

        scanned = findings = 0
        if language in PATTERNS:
            for path in sorted(hashes):
                if Path(path).suffix.lower() not in SUFFIXES[language]:
                    continue
                source = verified(path)
                scanned += 1
                for line, value in enumerate(source.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                    if not value.lstrip().startswith(("//", "/*", "*")) and PATTERNS[language].search(value):
                        findings += 1
                        leads.append({
                            "repository": name, "commit": commit, "language": language,
                            "path": path, "line": line, "kind": "lexical_inventory_lead",
                            "source_url": f"https://github.com/{name}/blob/{commit}/{path}#L{line}",
                        })
        semgrep_path = engine_artifact(slug, "semgrep-multilingual", semgrep_logs)
        if not semgrep_path and repo["semgrep"] == "report_produced":
            semgrep_path = EVIDENCE / "batch01-initial" / slug / "semgrep.stdout"
        crypto_path = engine_artifact(slug, "cryptoscan", crypto_logs)
        shard_summary_path = OUT / "bouncy-cryptoscan-shards" / "summary.json"
        sharded = load(shard_summary_path) if slug == "bcgit__bc-java" and shard_summary_path.is_file() else None
        sem_report = load(semgrep_path) if semgrep_path else None
        crypto_report = load(crypto_path) if crypto_path else None
        sem_hits = sem_report["results"] if sem_report else []
        crypto_hits = (crypto_report["findings"] or []) if crypto_report else []
        sem_lines = hit_lines(sem_hits, "path", "start", slug)
        crypto_lines = hit_lines(crypto_hits, "file", "line", slug)
        statuses.append({
            "repository": name, "commit": commit, "language": language,
            "pqmigrate": "replayed_go" if language == "Go" else repo["pqmigrate"],
            "semgrep": (
                ("report_with_errors" if sem_report.get("errors") else "report_produced")
                if sem_report is not None else engine_status(slug, "semgrep-multilingual", semgrep_exits, repo["semgrep"])
            ),
            "cryptoscan": (
                "report_produced" if crypto_report is not None
                else "sharded_reports_scope_differs" if sharded
                else engine_status(slug, "cryptoscan", cryptoscan_exits, repo["cryptoscan"])
            ),
            "semgrep_findings": len(sem_hits) if sem_report is not None else "",
            "semgrep_errors": len(sem_report.get("errors", [])) if sem_report is not None else "",
            "cryptoscan_findings": len(crypto_hits) if crypto_report is not None else sharded["findings"] if sharded else "",
            "cryptoscan_exit": next((exits[slug] for log in crypto_logs if slug in (exits := exit_codes(log))), ""),
            "cryptoscan_reported_files": crypto_report.get("filesScanned", "") if crypto_report else sharded["reported_files"] if sharded else "",
            "semgrep_cryptoscan_same_line_sites": len(sem_lines & crypto_lines) if sem_report is not None and crypto_report is not None else "",
            "lexical_files": scanned, "lexical_leads": findings,
        })
    assert len(python_rows) == len(queue) == 942
    assert len(statuses) == 11
    write_csv("python-anchor-triage.csv", python_rows)
    write_csv("multilingual-inventory-leads.csv", leads)
    write_csv("repository-coverage-updated.csv", statuses)
    print(dict(Counter(row["anchor_status"] for row in python_rows)))
    print([(row["repository"], row["lexical_files"], row["lexical_leads"]) for row in statuses if row["lexical_files"]])


if __name__ == "__main__":
    main()
