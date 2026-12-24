"""
Go Language Crypto Scanner
============================
Scans Go source files (.go) for quantum-vulnerable crypto primitives.

TWO-LAYER GO ANALYSIS:
──────────────────────
This module retains lightweight regex discovery for inventory coverage.  D4
adds a separate Tree-sitter Go syntax-tree resolver in resolver/go_semantic.py.
An import proves only that a package is present; it does not prove whether an
RSA key signs, verifies, encrypts a generated session secret, or is unused.
The semantic resolver therefore links supported same-function key flows and
returns UNKNOWN when evidence is absent, malformed, shadowed, or conflicting.

TWO SCAN PHASES:
─────────────────
Phase 1 — Import detection:
  Go has two import syntaxes:
    a) Single:  import "crypto/rsa"
    b) Block:   import (
                    "crypto/rsa"
                    rsa2 "crypto/rsa"   ← aliased
                    _ "crypto/dsa"      ← blank (side-effect import)
                )
  We extract every quoted path from both forms, then look it up
  in GO_IMPORT_PATTERNS.

Phase 2 — Call detection:
  Some crypto usage bypasses explicit imports (generated code, dot-imports).
  We scan every line for known call patterns: `rsa.GenerateKey(`,
  `md5.New(`, `tls.Config{`, `elliptic.P256(` etc.

DEDUPLICATION:
───────────────
Same as the Python scanner: one finding per (file, primitive name).
If `crypto/rsa` appears in 8 import lines, we report it once at the
first occurrence. Helps keep reports readable.

LANGUAGE DETECTION:
────────────────────
scan_directory() auto-detects Go vs Python based on file counts.
In a Go repo, only .go files are scanned. In mixed repos, both.
"""

import os
import re
from pathlib import Path

from .python_scanner import Finding  # reuse same Finding dataclass
from .go_patterns import GO_IMPORT_PATTERNS, GO_CALL_PATTERNS
from .patterns import RISK_ORDER
from ..resolver.go_semantic import GoRoleAnalyzer, go_semantic_parser_available, infer_go_rsa_operations
from ..resolver.go_recipient_flow import infer_recipient_operations


# ── Compiled regex patterns for Go import syntax ──────────────────────────────

# Matches: import "path/to/package"
_RE_SINGLE_IMPORT = re.compile(
    r'^\s*import\s+"([^"]+)"',
    re.MULTILINE,
)

# Matches the entire import (...) block content
_RE_IMPORT_BLOCK = re.compile(
    r'\bimport\s*\(([^)]*)\)',
    re.DOTALL,
)

# Within a block: matches any "quoted/path" (with optional alias or _)
_RE_QUOTED_PATH = re.compile(r'"([^"]+)"')


# ── Public API ────────────────────────────────────────────────────────────────

def scan_go_file(filepath: str) -> list[Finding]:
    """
    Scan a single Go source file.
    Returns list of findings sorted by risk level then line number.

    WHEN TO USE:
      Called automatically by scan_go_directory() for every .go file.
      Can also be called directly on a single file.
    """
    try:
        content = Path(filepath).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []

    findings:   list[Finding] = []
    seen_names: set[str]      = set()   # deduplicate by primitive name

    # ── Phase 1: Import detection ─────────────────────────────────────────────
    for import_path, line_no in _extract_imports(content):
        _try_match(import_path, line_no, "go_import",
                   f'import "{import_path}"',
                   filepath, seen_names, findings)

    # ── Phase 2: Call/attribute detection ─────────────────────────────────────
    lines = content.split("\n")
    for i, line in enumerate(lines, start=1):
        # Skip comment lines (// and block comments)
        stripped = line.lstrip()
        if stripped.startswith("//"):
            continue
        for call_regex, pattern_key, display in GO_CALL_PATTERNS:
            if re.search(call_regex, line):
                if pattern_key in GO_IMPORT_PATTERNS:
                    pattern = GO_IMPORT_PATTERNS[pattern_key]
                    if pattern.name not in seen_names:
                        seen_names.add(pattern.name)
                        findings.append(Finding(
                            filepath=filepath,
                            line=i,
                            col=0,
                            match_type="go_call",
                            match_text=display,
                            pattern=pattern,
                        ))

    # Keep the import as an inventory lead and each proven operation as its
    # own observation.  A regex call candidate is never promoted by proximity.
    if go_semantic_parser_available() and any(f'"crypto/{name}"' in content
            for name in ("ed25519", "ecdh", "x509", "ecdsa")):
        analyzer = GoRoleAnalyzer(content, filepath)
        operations = list(analyzer.additional_operations())
        if '"crypto/ecdsa"' in content:
            operations.extend(("crypto/ecdsa", result) for result in analyzer.infer_ecdsa_operations())
        from dataclasses import replace
        callers = analyzer.wrapper_callers(operations)
        for package, result in operations:
            refs = callers.get((result.evidence_line, result.evidence_col))
            if refs:
                summary = ", ".join(refs[:10])
                if len(refs) > 10:
                    summary += f" (+{len(refs)-10} more)"
                result = replace(result, evidence=f"{result.evidence} Same-file wrapper calls: {summary}.")
            findings.append(Finding(
                filepath=filepath,
                line=result.evidence_line,
                col=result.evidence_col,
                match_type="linked_call",
                match_text=result.call_text,
                pattern=GO_IMPORT_PATTERNS[package],
                inference=result,
            ))

    if '"crypto/rsa"' in content:
        rsa_pattern = GO_IMPORT_PATTERNS["crypto/rsa"]
        for result in infer_go_rsa_operations(content, filepath):
            if result.evidence_line is None or result.evidence_col is None:
                continue
            findings.append(Finding(
                filepath=filepath,
                line=result.evidence_line,
                col=result.evidence_col,
                match_type="linked_call",
                match_text=result.call_text or "RSA call",
                pattern=rsa_pattern,
            ))

    return sorted(findings,
                  key=lambda f: (RISK_ORDER[f.pattern.risk], f.line))


def scan_go_directory(
    root:          str,
    exclude_dirs:  set[str] | None = None,
    max_files:     int = 50_000,
    progress=None,
    cache=None,
) -> list[Finding]:
    """
    Recursively scan all .go files under root.

    WHEN TO USE:
      Called by the multi-language _run_scan() in cli.py when Go files
      are detected in the target directory.

    EXCLUDES by default:
      vendor/   — dependency mirror, not your code
      testdata/ — test fixtures
      _test.go  — test files included by default (they use crypto too)
    """
    exclude_dirs = exclude_dirs or {
        ".git", "vendor", "node_modules",
        ".tox", "dist", "build",
    }
    all_findings: list[Finding] = []
    sources: dict[str, str] = {}
    count = 0

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in exclude_dirs]

        for fname in filenames:
            if not fname.endswith(".go"):
                continue
            fpath    = os.path.join(dirpath, fname)
            findings = cache.read(fpath, scan_go_file) if cache else scan_go_file(fpath)
            all_findings.extend(findings)
            if progress:
                progress.update(fpath, len(findings))
            try:
                sources[fpath] = Path(fpath).read_text(encoding="utf-8", errors="replace")
            except OSError:
                pass
            count += 1
            if count >= max_files:
                break
        if count >= max_files:
            break

    recipient_roles = infer_recipient_operations(sources)
    for finding in all_findings:
        if finding.match_type == "linked_call" and finding.inference is None:
            finding.inference = recipient_roles.get((finding.filepath, finding.line, finding.col))

    if go_semantic_parser_available() and count < max_files:
        from pqc_migration_tool.resolver.go_callers import attach_go_callers
        from .patterns import Pattern, Family, Risk

        def add_field(path, package, result):
            pattern = (GO_IMPORT_PATTERNS[package] if package != "crypto" else
                       Pattern("Go crypto.Signer", Family.SIG, Risk.HIGH, False,
                               "Review", "Identify the concrete key before migration."))
            finding = Finding(path, result.evidence_line, result.evidence_col,
                              "linked_call", result.call_text, pattern, result)
            all_findings.append(finding)
            return finding

        attach_go_callers(sources, all_findings, add_field)

    return sorted(all_findings,
                  key=lambda f: (RISK_ORDER[f.pattern.risk], f.filepath, f.line))


def count_go_files(root: str, exclude_dirs: set[str] | None = None) -> int:
    """Count .go files under root (for the file-count summary)."""
    exclude_dirs = exclude_dirs or {".git", "vendor", "node_modules"}
    total = 0
    for dirpath, dirnames, _ in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in exclude_dirs]
        total += sum(1 for f in os.listdir(dirpath) if f.endswith(".go"))
    return total


def detect_primary_language(root: str) -> str:
    """Dispatch both supported languages whenever both are present."""
    py_count = go_count = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames
                       if d not in {".git", "vendor", "__pycache__", "venv"}]
        for f in filenames:
            if f.endswith(".py"):
                py_count += 1
            elif f.endswith(".go"):
                go_count += 1

    if py_count == 0 and go_count == 0:
        return "unknown"
    if py_count == 0:
        return "go"
    if go_count == 0:
        return "python"
    return "mixed"


# ── Internal helpers ──────────────────────────────────────────────────────────

def _extract_imports(content: str) -> list[tuple[str, int]]:
    """
    Extract all import paths and their line numbers from Go source.
    Returns [(import_path, 1-indexed line number), ...]

    WHY line numbers:
      Report output always shows the exact line so developers can jump
      straight to the finding with their editor.
    """
    result: list[tuple[str, int]] = []

    # Single-line: import "path"
    for m in _RE_SINGLE_IMPORT.finditer(content):
        path     = m.group(1)
        line_no  = content[: m.start()].count("\n") + 1
        result.append((path, line_no))

    # Block: import ( ... )
    for block_m in _RE_IMPORT_BLOCK.finditer(content):
        block   = block_m.group(1)
        b_start = block_m.start(1)
        for path_m in _RE_QUOTED_PATH.finditer(block):
            path    = path_m.group(1)
            abs_off = b_start + path_m.start()
            line_no = content[:abs_off].count("\n") + 1
            result.append((path, line_no))

    return result


def _try_match(
    import_path: str,
    line_no:     int,
    match_type:  str,
    match_text:  str,
    filepath:    str,
    seen_names:  set[str],
    findings:    list[Finding],
) -> None:
    """
    Try to match import_path against GO_IMPORT_PATTERNS.
    Checks exact match first, then prefix match.
    Adds a Finding if matched and not already seen.
    """
    # Exact match
    if import_path in GO_IMPORT_PATTERNS:
        pattern = GO_IMPORT_PATTERNS[import_path]
        if pattern.name not in seen_names:
            seen_names.add(pattern.name)
            findings.append(Finding(
                filepath=filepath,
                line=line_no,
                col=0,
                match_type=match_type,
                match_text=match_text,
                pattern=pattern,
            ))
        return

    # Prefix match — catches sub-packages e.g. "crypto/rsa/internal/..."
    for key in GO_IMPORT_PATTERNS:
        if import_path.startswith(key + "/") or import_path == key:
            pattern = GO_IMPORT_PATTERNS[key]
            if pattern.name not in seen_names:
                seen_names.add(pattern.name)
                findings.append(Finding(
                    filepath=filepath,
                    line=line_no,
                    col=0,
                    match_type=match_type,
                    match_text=match_text,
                    pattern=pattern,
                ))
            return
