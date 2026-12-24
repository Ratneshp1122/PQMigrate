"""D81-83 & D89. Local fixture policy. No write-to-target capability."""
from pathlib import Path
import ast, difflib, hashlib, json

KB=json.loads(Path(__file__).with_name("rules.json").read_text())
CHECKS=("provider","language","runtime","protocol","certificates","message_size",
        "storage","external_clients","hardware","key_distribution","wire_format","rollback")
REQUIRED=("confirmed","playbook","compatible","original","compile","transformed","interop",
          "performance","rollback","human_approval")

def plan(primitive,role,capabilities):
    rule=next((r for r in KB["rules"] if primitive in r["sources"] and role==r["role"]),None)
    missing=[key for key in CHECKS if capabilities.get(key) is not True]
    if not rule or not rule["fixture"]:
        missing.append("manual protocol design required")
    return dict(version=KB["version"],rule=rule,blockers=missing,preview=not missing)

def gate(facts):
    missing=[k for k in REQUIRED if facts.get(k) is not True]
    return dict(blockers=missing,eligible_for_manual_application=not missing)

def preview(source,requirements,decision):
    here=Path(__file__).parent
    if source!=(here/"fixture.py").read_text() or requirements!=(here/"rsa.txt").read_text():
        raise ValueError("Outside frozen fixture")
    if not decision["preview"] or decision["rule"]["target"]!="ML-DSA-65":
        raise ValueError("Unsupported transformation")
    node=ast.parse(source)
    target,=[n for n in node.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=="PROVIDER"]
    if ast.literal_eval(target.value)!="RSA": raise ValueError("Stale selector")
    lines=source.splitlines(keepends=True)
    lines[target.lineno-1]='PROVIDER = "ML-DSA-65"\n'
    patched="".join(lines)
    deps=requirements+"pqcrypto==1.0.0\n"
    def diff(a,b,name):
        return "".join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),"a/"+name,"b/"+name))
    return patched,deps,diff(source,patched,"fixture.py")+diff(requirements,deps,"requirements.txt")
