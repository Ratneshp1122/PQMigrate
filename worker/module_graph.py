"""Local module edges and bounded paths to files containing observed operations."""
from collections import defaultdict, deque
from pathlib import PurePosixPath
import ast
import posixpath


def imports(file, raw):
    suffix = PurePosixPath(file).suffix
    folder = posixpath.dirname(file)
    if suffix == ".py":
        try:
            module = ast.parse(raw)
        except (SyntaxError, ValueError, RecursionError):
            return
        for node in ast.walk(module):
            if isinstance(node, ast.Import):
                for item in node.names:
                    yield item.name.replace(".", "/"), (".py","/__init__.py")
            elif isinstance(node, ast.ImportFrom) and node.module:
                base = folder+"/" if folder and node.level else ""
                yield base+"../"*max(node.level-1,0)+node.module.replace(".", "/"), (".py","/__init__.py")
    elif suffix in {".ts",".tsx",".js",".mjs",".cjs"}:
        from tree_sitter import Language, Parser
        import tree_sitter_javascript as js
        import tree_sitter_typescript as ts
        language = {".ts":ts.language_typescript,".tsx":ts.language_tsx}.get(suffix,js.language)
        root = Parser(Language(language())).parse(raw).root_node
        if root.has_error:
            return
        for node in root.named_children:
            if node.type not in {"import_statement","export_statement"}:
                continue
            source = node.child_by_field_name("source")
            if source and not node.text.startswith((b"import type",b"export type")):
                spec = source.text[1:-1].decode("utf8")
                if spec.startswith("."):
                    path = posixpath.join(folder,spec)
                    if path.endswith(".js"):
                        yield path[:-3], (".js",".ts",".tsx")
                    else:
                        yield path, ("",".ts",".tsx",".js","/index.ts","/index.js")


def module_edges(tree, files, records):
    names = {item["path"] for item in files}
    observed = {row["finding"]["location"]["file_path"] for row in records
                if row["finding"]["detection_type"]=="linked_operation"}
    if not observed:
        return
    parents = defaultdict(set)
    for file in sorted(names):
        if not file.endswith((".py",".ts",".tsx",".js",".mjs",".cjs")):
            continue
        try:
            for stem, endings in imports(file,(tree/file).read_bytes()):
                candidates = {posixpath.normpath(stem+ext) for ext in endings} & names
                if len(candidates) == 1 and file not in candidates:
                    dependency = candidates.pop()
                    parents[dependency].add(file)
        except UnicodeError:
            continue
    queue = deque((f,0) for f in sorted(observed))
    seen = set(observed)
    while queue:
        child, depth = queue.popleft()
        if depth >= 8:
            continue
        for parent in sorted(parents[child]):
            yield "file:"+parent, "imports_module", "file:"+child
            if parent not in seen:
                seen.add(parent)
                queue.append((parent,depth+1))
