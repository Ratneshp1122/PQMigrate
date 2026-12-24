"""
Python AST-Based Crypto Scanner
==================================
Walks Python source files using the ast module.
Detects: import statements, function calls, attribute accesses.

Usage:
  from pqc_migration_tool.scanner.python_scanner import scan_file, scan_directory
"""

import ast
import os
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import TYPE_CHECKING, Iterator

if TYPE_CHECKING:
    from ..resolver.context_inference import InferenceResult

from .patterns import (
    ATTRIBUTE_PATTERNS,
    CALL_PATTERNS,
    Family,
    IMPORT_PATTERNS,
    Pattern,
    Risk,
    RISK_ORDER,
)


# ── Finding dataclass ──────────────────────────────────────────────────────────
@dataclass
class Finding:
    filepath:   str
    line:       int
    col:        int
    match_type: str     # "import" | "from_import" | "call" | "attribute"
    match_text: str     # The source text that triggered this
    pattern:    Pattern
    inference: "InferenceResult | None" = None

    @property
    def is_vulnerable(self) -> bool:
        return self.pattern.risk != Risk.SAFE

    @property
    def risk_score(self) -> int:
        """Numeric score for sorting/aggregation."""
        return {Risk.CRITICAL: 100, Risk.HIGH: 70,
                Risk.MEDIUM: 40, Risk.SAFE: 0}[self.pattern.risk]

    def as_dict(self) -> dict:
        return {
            "file":         self.filepath,
            "line":         self.line,
            "primitive":    self.pattern.name,
            "family":       self.pattern.family.value,
            "risk":         self.pattern.risk.value,
            "harvest_risk": self.pattern.harvest_risk,
            "replacement":  self.pattern.replacement,
            "guidance":     self.pattern.guidance,
            "match_type":   self.match_type,
            "match_text":   self.match_text,
        }


# ── AST visitor ───────────────────────────────────────────────────────────────
_ASYMMETRIC = "cryptography.hazmat.primitives.asymmetric."
_SIGNATURE_TYPES = {
    _ASYMMETRIC + module + "." + prefix + kind: (module, kind)
    for module, prefix in (("ec", "EllipticCurve"), ("ed25519", "Ed25519"), ("ed448", "Ed448"))
    for kind in ("PrivateKey", "PublicKey")
}


class _CryptoVisitor(ast.NodeVisitor):
    def __init__(self, filepath: str, tree: ast.AST):
        self.filepath = filepath
        self.findings: list[Finding] = []
        # Each lexical scope owns its import aliases and shadowed names.
        self._scopes: list[dict[str, str | None]] = [{}]
        self._type_aliases: dict[str, frozenset[str]] = {}
        self._key_types: list[dict[str, frozenset[str]]] = [{}]
        self._key_locations: list[dict[str, ast.stmt]] = [{}]
        self._member_types: list[dict[str, frozenset[str]]] = []
        self._member_receivers: list[str | None] = []
        self._parents = {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}

    # ── Import detection ───────────────────────────────────────────────────────

    def visit_Import(self, node: ast.Import):
        for alias in node.names:
            module = alias.name
            local  = alias.asname or alias.name.split(".")[0]
            self._scopes[-1][local] = module if alias.asname else local
            self._check_import(module, node.lineno, node.col_offset,
                               f"import {module}")
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom):
        module = node.module or ""
        for alias in node.names:
            name       = alias.name
            local      = alias.asname or name
            full_path  = f"{module}.{name}"

            # Register for later call detection
            self._scopes[-1][local] = full_path

            # Try most-specific path first, then parent module
            matched = self._check_import(
                full_path, node.lineno, node.col_offset,
                f"from {module} import {name}")
            if not matched:
                self._check_import(
                    module, node.lineno, node.col_offset,
                    f"from {module} import {name}")
        self.generic_visit(node)

    def _check_import(self, module: str, line: int, col: int,
                      text: str) -> bool:
        """Check module string against pattern registry. Returns True if matched."""
        # Exact match
        if module in IMPORT_PATTERNS:
            self._add(IMPORT_PATTERNS[module], line, col, "import", text)
            return True
        # Prefix match — catches e.g. "cryptography.hazmat.primitives.asymmetric.rsa.RSAPrivateKey"
        for key in IMPORT_PATTERNS:
            if module.startswith(key + ".") or module == key:
                self._add(IMPORT_PATTERNS[key], line, col, "import", text)
                return True
        return False

    # ── Call detection (hashlib.md5(), etc.) ──────────────────────────────────

    def visit_Call(self, node: ast.Call):
        call_str = self._node_to_str(node.func)
        if call_str:
            parts = call_str.split(".")
            resolved = self._resolve_root(parts[0])
            if resolved is not None:
                resolved_full = ".".join([resolved, *parts[1:]])
                pattern = CALL_PATTERNS.get(resolved_full)
                if pattern is not None:
                    self._add(pattern, node.lineno, node.col_offset,
                              "call", call_str + "()")
        if isinstance(node.func, ast.Attribute) and node.func.attr in {"sign", "verify"}:
            self._add_typed_signature(node)
        self.generic_visit(node)

    def _resolved_name(self, node: ast.AST) -> str:
        dotted = self._node_to_str(node)
        if not dotted:
            return ""
        first, *rest = dotted.split(".")
        root = self._resolve_root(first)
        return ".".join([root, *rest]) if root else ""

    def _signature_annotation(self, annotation: ast.AST | None) -> frozenset[str]:
        if annotation is None:
            return frozenset()
        name = self._resolved_name(annotation)
        if name in _SIGNATURE_TYPES:
            return frozenset({name})
        if isinstance(annotation, ast.Name):
            return self._type_aliases.get(annotation.id, frozenset())
        if isinstance(annotation, ast.BinOp) and isinstance(annotation.op, ast.BitOr):
            left = self._signature_annotation(annotation.left)
            right = self._signature_annotation(annotation.right)
            return left | right if left and right else frozenset()
        if isinstance(annotation, ast.Subscript) and self._resolved_name(annotation.value) == "typing.Union":
            choices = annotation.slice.elts if isinstance(annotation.slice, ast.Tuple) else [annotation.slice]
            members = [self._signature_annotation(choice) for choice in choices]
            if all(members):
                return frozenset().union(*members)
        return frozenset()

    def _signature_value(self, value: ast.AST) -> frozenset[str]:
        if (isinstance(value, ast.Attribute) and isinstance(value.value, ast.Name)
                and self._member_receivers and value.value.id == self._member_receivers[-1]
                and self._member_types):
            return self._member_types[-1].get(value.attr, frozenset())
        if isinstance(value, ast.Name):
            assigned = self._key_locations[-1].get(value.id)
            if assigned is not None:
                statement = value
                while not isinstance(statement, ast.stmt) and statement in self._parents:
                    statement = self._parents[statement]
                parent = self._parents.get(assigned)
                same_block = parent is not None and any(
                    isinstance(items, list) and statement in items and assigned in items
                    for _, items in ast.iter_fields(parent)
                )
                if not same_block:
                    return frozenset()
            return self._key_types[-1].get(value.id, frozenset())
        if isinstance(value, ast.IfExp):
            check, converted, original = value.test, value.body, value.orelse
            if (
                isinstance(original, ast.Name)
                and isinstance(check, ast.Call) and self._resolved_name(check.func) in {"isinstance", "builtins.isinstance"}
                and len(check.args) == 2 and isinstance(check.args[0], ast.Name) and check.args[0].id == original.id
                and isinstance(converted, ast.Call) and not converted.args and not converted.keywords
                and isinstance(converted.func, ast.Attribute) and converted.func.attr == "public_key"
                and isinstance(converted.func.value, ast.Name) and converted.func.value.id == original.id
            ):
                types = self._signature_value(original)
                options = check.args[1].elts if isinstance(check.args[1], ast.Tuple) else [check.args[1]]
                private = {self._resolved_name(item) for item in options}
                expected = {item for item in types if _SIGNATURE_TYPES[item][1] == "PrivateKey"}
                if private == expected and expected:
                    return frozenset(item.removesuffix("PrivateKey") + "PublicKey" if item in private else item for item in types)
        return frozenset()

    def _add_typed_signature(self, node: ast.Call):
        from ..resolver.context_inference import InferenceResult
        from ..schema.models import ConfidenceLevel, CryptoOperation, CryptoRole

        method = node.func.attr
        expected = "PrivateKey" if method == "sign" else "PublicKey"
        types = self._signature_value(node.func.value)
        modules = {module for module, kind in (_SIGNATURE_TYPES[item] for item in types) if kind == expected}
        if not types or any(_SIGNATURE_TYPES[item][1] != expected for item in types):
            return
        if modules == {"ec"}:
            if not any(isinstance(arg, ast.Call) and self._resolved_name(arg.func) == _ASYMMETRIC + "ec.ECDSA" for arg in node.args):
                return
            pattern = replace(IMPORT_PATTERNS[_ASYMMETRIC + "ec"], name="ECDSA (signatures)",
                              family=Family.SIG, harvest_risk=False, replacement="ML-DSA-65 (FIPS 204)",
                              guidance="ECDSA is quantum-vulnerable. Review ML-DSA interoperability.")
        elif modules <= {"ed25519", "ed448"}:
            base = IMPORT_PATTERNS[_ASYMMETRIC + sorted(modules)[0]]
            pattern = base if len(modules) == 1 else replace(
                base, name="EdDSA (Ed25519 or Ed448 signatures)", replacement="ML-DSA (FIPS 204)",
                guidance="EdDSA is quantum-vulnerable. Confirm the key variant and required security level.",
            )
        else:
            return
        call = self._node_to_str(node.func) + "()"
        self._add(pattern, node.lineno, node.col_offset, "linked_call", call, inference=InferenceResult(
            role=CryptoRole.SIGNATURE,
            operation=CryptoOperation.SIGN if method == "sign" else CryptoOperation.VERIFY,
            confidence=ConfidenceLevel.INFERRED,
            evidence=f"Line {node.lineno}: {call} has a receiver linked to {pattern.name} by imported key types.",
            evidence_line=node.lineno, evidence_col=node.col_offset, call_text=call,
        ))

    def _resolve_root(self, name: str) -> str | None:
        for scope in reversed(self._scopes):
            if name in scope:
                return scope[name]
        return name

    def visit_FunctionDef(self, node: ast.FunctionDef):
        self._scopes[-1][node.name] = None
        for decorator in node.decorator_list:
            self.visit(decorator)
        for default in [*node.args.defaults, *node.args.kw_defaults]:
            if default is not None:
                self.visit(default)
        parameters = node.args.posonlyargs + node.args.args + node.args.kwonlyargs
        if node.args.vararg:
            parameters.append(node.args.vararg)
        if node.args.kwarg:
            parameters.append(node.args.kwarg)
        rebound = {
            item.id for statement in node.body for item in ast.walk(statement)
            if isinstance(item, ast.Name) and isinstance(item.ctx, (ast.Store, ast.Del))
        }
        key_types = {parameter.arg: types for parameter in parameters
                     if parameter.arg not in rebound and (types := self._signature_annotation(parameter.annotation))}
        self._scopes.append({parameter.arg: None for parameter in parameters})
        self._key_types.append(key_types)
        self._key_locations.append({})
        receiver = parameters[0].arg if parameters else None
        if receiver in rebound or any(self._node_to_str(d) in {"staticmethod", "classmethod"}
                                      for d in node.decorator_list):
            receiver = None
        # Only immediate class methods may consume the class member summary.
        self._member_receivers.append(receiver if isinstance(self._parents.get(node), ast.ClassDef) else None)
        for statement in node.body:
            self.visit(statement)
        self._member_receivers.pop()
        self._scopes.pop()
        self._key_types.pop()
        self._key_locations.pop()

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node: ast.ClassDef):
        self._scopes[-1][node.name] = None
        for expression in [*node.decorator_list, *node.bases]:
            self.visit(expression)
        self._scopes.append({})
        self._key_types.append({})
        self._key_locations.append({})
        self._member_types.append(self._constructor_members(node))
        for statement in node.body:
            self.visit(statement)
        self._member_types.pop()
        self._scopes.pop()
        self._key_types.pop()
        self._key_locations.pop()

    def _constructor_members(self, node: ast.ClassDef) -> dict[str, frozenset[str]]:
        """Bounded PyNaCl instance members; unknown writes invalidate the field.

        This is a source-shape summary, not whole-program points-to analysis.
        External mutation, inheritance and arbitrary alias flows are not resolved.
        """
        constructors = {"nacl.signing.VerifyKey": "PublicKey", "nacl.signing.SigningKey": "PrivateKey"}
        found: dict[str, frozenset[str]] = {}
        blocked: set[str] = set()
        for method in node.body:
            if not isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            args = method.args.posonlyargs + method.args.args
            if not args:
                continue
            receiver = args[0].arg
            local_names = {a.arg for a in [*args, *method.args.kwonlyargs]}
            local_names.update(n.id for n in ast.walk(method) if isinstance(n, ast.Name)
                               and isinstance(n.ctx, (ast.Store, ast.Del)))
            if any(isinstance(n, ast.Name) and n.id == receiver and isinstance(n.ctx, (ast.Store, ast.Del))
                   for n in ast.walk(method)):
                return {}
            for item in ast.walk(method):
                if isinstance(item, ast.Call) and self._node_to_str(item.func) in {"setattr", "delattr"}:
                    if item.args and isinstance(item.args[0], ast.Name) and item.args[0].id == receiver:
                        return {}
                if not (isinstance(item, ast.Attribute) and isinstance(item.value, ast.Name)
                        and item.value.id == receiver and isinstance(item.ctx, (ast.Store, ast.Del))):
                    continue
                parent = self._parents.get(item)
                value = parent.value if isinstance(parent, (ast.Assign, ast.AnnAssign)) else None
                # Explicit None initialization is compatible with an optional key.
                if isinstance(value, ast.Constant) and value.value is None:
                    continue
                if isinstance(parent, (ast.Tuple, ast.List)):
                    assignment = self._parents.get(parent)
                    if (isinstance(assignment, ast.Assign) and isinstance(assignment.value, (ast.Tuple, ast.List))
                            and all(isinstance(v, ast.Constant) and v.value is None for v in assignment.value.elts)):
                        continue
                types = frozenset()
                owner = parent
                while owner is not None and not isinstance(owner, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    owner = self._parents.get(owner)
                if method.name == "__init__" and owner is method and isinstance(value, ast.Call):
                    root = self._node_to_str(value.func).split(".")[0]
                    if root not in local_names and any(scope.get(root) for scope in self._scopes):
                        kind = constructors.get(self._resolved_name(value.func))
                        if kind:
                            types = frozenset({_ASYMMETRIC + "ed25519.Ed25519" + kind})
                if types:
                    found[item.attr] = found.get(item.attr, frozenset()) | types
                else:
                    blocked.add(item.attr)
        return {name: types for name, types in found.items() if name not in blocked}

    def visit_Assign(self, node: ast.Assign):
        self.visit(node.value)
        types = self._signature_value(node.value)
        for target in node.targets:
            self._shadow_assigned_names(target)
            if isinstance(target, ast.Name):
                if types:
                    self._key_types[-1][target.id] = types
                    self._key_locations[-1][target.id] = node
                if len(self._scopes) == 1 and self._resolved_name(node.value) not in {"typing.Never", "typing_extensions.Never"}:
                    self._type_aliases.pop(target.id, None)

    def visit_AnnAssign(self, node: ast.AnnAssign):
        if (len(self._scopes) == 1 and isinstance(node.target, ast.Name)
                and self._resolved_name(node.annotation) in {"typing.TypeAlias", "typing_extensions.TypeAlias"}):
            types = self._signature_annotation(node.value)
            if types:
                self._type_aliases[node.target.id] = types
        if node.value is not None:
            self.visit(node.value)
        self._shadow_assigned_names(node.target)

    def visit_AugAssign(self, node: ast.AugAssign):
        self.visit(node.value)
        self._shadow_assigned_names(node.target)

    visit_NamedExpr = visit_AugAssign

    def visit_Delete(self, node: ast.Delete):
        for target in node.targets:
            if isinstance(target, ast.Name):
                self._key_types[-1].pop(target.id, None)
                self._key_locations[-1].pop(target.id, None)

    def _shadow_assigned_names(self, target: ast.AST):
        for child in ast.walk(target):
            if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Store):
                self._scopes[-1][child.id] = None
                self._key_types[-1].pop(child.id, None)
                self._key_locations[-1].pop(child.id, None)

    # ── Attribute detection (ssl.PROTOCOL_TLSv1, etc.) ───────────────────────

    def visit_Attribute(self, node: ast.Attribute):
        attr_str = self._node_to_str(node)
        if attr_str and attr_str in ATTRIBUTE_PATTERNS:
            self._add(ATTRIBUTE_PATTERNS[attr_str], node.lineno,
                      node.col_offset, "attribute", attr_str)
        self.generic_visit(node)

    # ── Helpers ───────────────────────────────────────────────────────────────

    @staticmethod
    def _node_to_str(node: ast.expr) -> str:
        """Convert an AST node to its dotted string representation."""
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Attribute):
            parent = _CryptoVisitor._node_to_str(node.value)
            return f"{parent}.{node.attr}" if parent else node.attr
        return ""

    def _add(self, pattern: Pattern, line: int, col: int,
             match_type: str, text: str, inference=None):
        """Keep one import lead per primitive, but preserve distinct call sites."""
        for existing in self.findings:
            if existing.pattern.name != pattern.name:
                continue
            if match_type == "import" and existing.match_type == "import":
                return
            if (existing.match_type, existing.line, existing.col) == (match_type, line, col):
                return
        self.findings.append(Finding(
            filepath=self.filepath,
            line=line,
            col=col,
            match_type=match_type,
            match_text=text,
            pattern=pattern,
            inference=inference,
        ))


# ── Public API ────────────────────────────────────────────────────────────────

def scan_file(filepath: str) -> list[Finding]:
    """Scan a single Python file. Returns list of findings."""
    try:
        source = Path(filepath).read_text(encoding="utf-8", errors="replace")
        tree   = ast.parse(source, filename=filepath)
    except (SyntaxError, OSError):
        return []
    visitor = _CryptoVisitor(filepath, tree)
    visitor.visit(tree)
    # An import is only an inventory lead. Emit supported RSA operations as
    # separate observations at the decisive call, never at the import line.
    from pqc_migration_tool.resolver.context_inference import infer_rsa_operations

    if "rsa" in source.lower():
        rsa_pattern = IMPORT_PATTERNS["cryptography.hazmat.primitives.asymmetric.rsa"]
        for result in infer_rsa_operations(source, filepath, tree=tree):
            if result.evidence_line is None or result.evidence_col is None:
                continue
            visitor._add(
                rsa_pattern, result.evidence_line, result.evidence_col,
                "linked_call", result.call_text or "RSA operation()",
            )
    # Sort: vulnerable first, then by line number
    return sorted(
        visitor.findings,
        key=lambda f: (RISK_ORDER[f.pattern.risk], f.line)
    )


def scan_directory(
    root: str,
    exclude_dirs:    set[str] | None = None,
    exclude_files:   set[str] | None = None,
    max_files:       int = 50_000,
    progress:        "ScanProgress | None" = None,
    stats:           "ScanStats | None"    = None,
    respect_gitignore: bool = True,
    cache=None,
) -> list[Finding]:
    """
    Recursively scan all .py files under root.
    Returns all findings, sorted by risk then file then line.

    NEW in Day 4:
      - respect_gitignore: skip files/dirs listed in .gitignore
      - ALWAYS_IGNORE_DIRS: skip vendor/, node_modules/, etc. unconditionally
      - MAX_FILE_BYTES: skip minified/generated files > 1 MB
      - progress: live display callback
      - stats: accumulate scan statistics
    """
    from .gitignore import (
        build_multi_ruleset, ALWAYS_IGNORE_DIRS,
        ALWAYS_IGNORE_EXTENSIONS, MAX_FILE_BYTES
    )

    exclude_dirs  = (exclude_dirs or set()) | ALWAYS_IGNORE_DIRS
    exclude_files = exclude_files or set()
    gitignore     = build_multi_ruleset(root) if respect_gitignore else None

    all_findings: list[Finding] = []
    count = 0

    for dirpath, dirnames, filenames in os.walk(root):
        # Prune: always-ignore dirs + gitignore dirs
        pruned = []
        for d in dirnames:
            if d in exclude_dirs:
                continue
            dpath = os.path.join(dirpath, d)
            if gitignore and gitignore.is_ignored(dpath, is_dir=True):
                continue
            pruned.append(d)
        dirnames[:] = pruned

        for fname in sorted(filenames):
            if not fname.endswith(".py"):
                continue
            if fname in exclude_files:
                continue
            # Skip unwanted extensions (e.g. .pyc edge cases)
            _, ext = os.path.splitext(fname)
            if ext in ALWAYS_IGNORE_EXTENSIONS:
                continue

            fpath = os.path.join(dirpath, fname)

            # Gitignore check
            if gitignore and gitignore.is_ignored(fpath, is_dir=False):
                if stats:
                    stats.record_skip(fpath, "gitignore")
                continue

            # Size guard — skip huge generated files
            try:
                if os.path.getsize(fpath) > MAX_FILE_BYTES:
                    if stats:
                        stats.record_skip(fpath, "too large (>1MB)")
                    continue
            except OSError:
                continue

            findings = cache.read(fpath, scan_file) if cache else scan_file(fpath)
            all_findings.extend(findings)

            if progress:
                progress.update(fpath, len(findings))
            if stats:
                stats.record_file(fpath, len(findings))

            count += 1
            if count >= max_files:
                break
        if count >= max_files:
            break

    return sorted(all_findings,
                  key=lambda f: (RISK_ORDER[f.pattern.risk], f.filepath, f.line))


def iter_python_files(
    root:             str,
    exclude_dirs:     set[str] | None = None,
    respect_gitignore: bool = True,
) -> "Iterator[str]":
    """Yield all .py file paths under root, respecting gitignore."""
    from .gitignore import build_multi_ruleset, ALWAYS_IGNORE_DIRS, MAX_FILE_BYTES

    exclude_dirs = (exclude_dirs or set()) | ALWAYS_IGNORE_DIRS
    gitignore    = build_multi_ruleset(root) if respect_gitignore else None

    for dirpath, dirnames, filenames in os.walk(root):
        pruned = []
        for d in dirnames:
            if d in exclude_dirs:
                continue
            dpath = os.path.join(dirpath, d)
            if gitignore and gitignore.is_ignored(dpath, is_dir=True):
                continue
            pruned.append(d)
        dirnames[:] = pruned

        for fname in filenames:
            if not fname.endswith(".py"):
                continue
            fpath = os.path.join(dirpath, fname)
            if gitignore and gitignore.is_ignored(fpath, is_dir=False):
                continue
            try:
                if os.path.getsize(fpath) > MAX_FILE_BYTES:
                    continue
            except OSError:
                continue
            yield fpath


# Lazy import guard for type hints only
try:
    from .progress import ScanProgress, ScanStats
except ImportError:
    ScanProgress = None  # type: ignore
    ScanStats    = None  # type: ignore

