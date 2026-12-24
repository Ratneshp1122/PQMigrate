"""Build traceable inventory edges and operator-supplied business review priorities."""
from pathlib import Path
from .dependencies import MANIFESTS, LIBRARIES, npm_links, package_id, dependencies


def evidence_graph(tree, files, records, errors):
    from .module_graph import module_edges
    from .tls_inventory import tls_edges
    edges = set(module_edges(tree, files, records))
    from .frameworks import framework_edges
    edges.update(framework_edges(tree,files))
    edges.update(tls_edges(tree, files, errors))
    manifests = {}
    for item in files:
        name = item["path"]
        path = tree / name
        if path.name not in MANIFESTS and path.suffix!=".csproj":
            continue
        manifests.setdefault(Path(name).parent, []).append(name)
        try:
            local = set()
            for relation, package, version in dependencies(path):
                node = package_id(package, version)
                local.add(("file:"+name, relation, node))
                if package.lower() in LIBRARIES:
                    local.add((node, "inventory_lead", "category:crypto-library"))
            if path.name == "package-lock.json":
                local.update(npm_links(path.read_text("utf8"), "file:"+name))
            edges.update(local)
        except (KeyError, ValueError, AttributeError, TypeError, RecursionError):
            errors.append(name + ": unsupported or invalid dependency manifest")
    for file in {row["finding"]["location"]["file_path"] for row in records}:
        supported = {".py":{"pyproject.toml","requirements.txt","Pipfile.lock"},
                     ".kt":{"build.gradle","build.gradle.kts"}, ".php":{"composer.lock"}, ".rb":{"Gemfile.lock"}, ".rs":{"Cargo.toml","Cargo.lock"}, ".go":{"go.mod","go.sum"}, ".java":{"pom.xml","build.gradle","build.gradle.kts"},
                     ".js":{"package.json","package-lock.json","yarn.lock"}}
        suffix = Path(file).suffix
        relevant = supported.get(".js" if suffix in {".mjs",".cjs",".ts",".tsx"} else suffix, set())
        for folder in Path(file).parents:
            nearest = [m for m in manifests.get(folder, []) if Path(m).name in relevant or (suffix==".cs" and m.endswith(".csproj"))]
            if nearest:
                edges.update(("file:"+file, "manifest_scope", "file:"+m) for m in nearest)
                break
    # Only connect a resolved wrapper to the nearest manifest in its own scope.
    providers = {(a,b.split(":")[1].split("@")[0]):b for a,rel,b in edges if rel=="dependencies"
                 and b.startswith(("package:jws@","package:jose@","package:jsonwebtoken@"))}
    scopes = {a:b for a,rel,b in edges if rel=="manifest_scope" and b.endswith("package.json")}
    local_sites = {}
    for record in records:
        finding = record["finding"]
        location = finding["location"]
        site = f"site:{location['file_path']}:{location['line_number']}:{location['column']}"
        if location["file_path"].endswith(".py") and finding["detection_type"]=="linked_operation":
            local_sites.setdefault(location["file_path"],[]).append((location["line_number"],site))
        edges.add(("file:"+location["file_path"], finding["detection_type"], site))
        edges.add((site, finding["operation"], "primitive:"+finding["primitive_name"]))
        provider = providers.get((scopes.get("file:"+location["file_path"]), finding["primitive_name"].lower()))
        if provider:
            edges.add((site, "declared_provider", provider))
        if finding["role"] != "unknown":
            edges.add((site, "role", finding["role"]))
    from .wrappers import wrapper_edges
    for file,sites in local_sites.items():
        edges.update(wrapper_edges(file,(tree/file).read_bytes(),sites))
    # A module dependency is weaker than evidence that the caller executes a site.
    for row in records:
        ir=row.get("operation_ir")
        if ir and ir["eligible"]:
            edges.add((ir["site"],"language","language:"+ir["language"]))
            edges.add((ir["site"],"confidence","confidence:"+ir["confidence"]))
    # Two-way JS/TS plus native bindings need an explicit import. Do not infer
    # calls from proximity. Link a Python extension wrapper to a JS file only
    # through a declared manifest mapping, never from matching basenames.
    fileset={f["path"] for f in files}
    for path in fileset:
        if Path(path).name!="pqmigrate-links.json":
            continue
        import json
        try:
            links=json.loads((tree/path).read_text("utf8"))
            if not isinstance(links,list) or len(links)>10000:
                raise ValueError
            validated=set()
            for pair in links:
                if not isinstance(pair,list) or len(pair)!=2 or not all(isinstance(x,str) and x in fileset for x in pair):
                    raise ValueError
                validated.add(("file:"+pair[0],"declared_dependency","file:"+pair[1]))
            edges.update(validated)
        except (ValueError,RecursionError):
            errors.append(path+": invalid dependency mapping")
    return [{"source": a, "relation": b, "target": c} for a,b,c in sorted(edges)]


def assess(records, context):
    # Unknown context must remain visible. This is a triage policy, not a probability.
    criticality = context.get("criticality", "unknown")
    lifetime = context.get("confidentiality_years")
    horizon = context.get("planning_horizon_years")
    duration = context.get("migration_years", 0)
    if criticality not in ("unknown", "low", "medium", "high") or any(
        value is not None and (type(value) is not int or not 0 <= value <= 200)
        for value in (lifetime, horizon, duration)
    ):
        raise ValueError("Invalid operator risk context")
    if duration is None or horizon == 0:
        raise ValueError("Invalid planning interval")
    relevant = [r["finding"]["id"] for r in records if
                r["finding"]["detection_type"] == "linked_operation" and
                r["finding"]["operation"] != "configure" and
                r["finding"]["role"] in {"key_establishment", "key_transport", "encryption"} and
                r["finding"]["status"] == "quantum_vulnerable"]
    hndl = "unknown"
    if relevant and lifetime is not None and horizon is not None:
        hndl = "review" if lifetime + duration >= horizon else "below configured horizon"
    factors = {"criticality": {"low": 1, "medium": 2, "high": 3}.get(criticality, 0),
               "confidentiality_operations": int(bool(relevant)),
               "planning_window": 3 if hndl == "review" else 0}
    return {"criticality": criticality, "policy": "triage-v1", "migration_years": duration,
            "score": sum(factors.values()), "factors": factors, "confidentiality_years": lifetime,
            "planning_horizon_years": horizon, "confidentiality_findings": relevant,
            "hndl": hndl, "review_priority": "high" if hndl == "review" or criticality == "high" else "manual"}
