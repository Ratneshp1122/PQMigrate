"""Read-only CycloneDX crypto projection for operator-provided CertPing files."""
import hashlib
import json
from pathlib import Path
import re


def projection(path, graph):
    path = Path(path)
    if not path.is_file() or path.stat().st_size > 8_000_000:
        raise ValueError("Expected a CBOM file up to 8 MB")
    raw = path.read_bytes()
    doc = json.loads(raw)
    if doc.get("bomFormat") != "CycloneDX" or doc.get("specVersion") not in ("1.6","1.7"):
        raise ValueError("Expected CycloneDX 1.6 or 1.7")
    refs, certs, edges = {}, set(), set()
    configured = {e["target"] for e in graph if e["relation"]=="configured_certificate"}
    for item in doc.get("components",[]):
        if item.get("type")!="cryptographic-asset":
            continue
        ref = item.get("bom-ref")
        if not isinstance(ref,str) or not ref or ref in refs:
            raise ValueError("Duplicate or missing crypto asset reference")
        props = item.get("cryptoProperties",{})
        kind = props.get("assetType")
        if kind not in {"algorithm","certificate","protocol","related-crypto-material"}:
            raise ValueError("Unsupported crypto asset")
        node = "external:"+kind+":"+hashlib.sha256(ref.encode()).hexdigest()[:24]
        refs[ref] = node
        if kind == "certificate":
            hashes = [h["content"] for h in item.get("hashes",[]) if h["alg"]=="SHA-256"]
            hashes.extend(p["value"] for p in item.get("properties",[])
                          if p["name"].lower() in {"certping:fingerprint","certping:sha256fingerprint",
                                                   "certping:fingerprintsha256","certping:sha256"})
            values = {v.lower().replace(":","") for v in hashes}
            if values:
                if len(values)!=1 or not re.fullmatch("[a-f0-9]{64}",next(iter(values))):
                    raise ValueError("Invalid or conflicting certificate fingerprint")
                cert = "cert:sha256:"+values.pop()
                certs.add(cert)
                edges.add((node,"exported_certificate",cert))
    for dep in doc.get("dependencies",[]):
        if dep.get("ref") not in refs:
            continue
        for target in dep.get("dependsOn",[]):
            if target in refs:
                edges.add((refs[dep["ref"]],"exported_dependency",refs[target]))
    graph.extend({"source":a,"relation":r,"target":b} for a,r,b in sorted(edges))
    return {"sha256":hashlib.sha256(raw).hexdigest(),"version":doc["specVersion"],
            "assets":len(refs),"fingerprints":len(certs),"configured_matches":len(certs & configured),
            "unmatched_configured":len(configured - certs)}
