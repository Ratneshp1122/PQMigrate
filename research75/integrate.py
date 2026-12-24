"""Join evidence without promoting proposed roles. File and provider provenance remain explicit."""
from datetime import date
import sys
from pathlib import Path
from .dataset import STUDY,OUT,REV,ENGINE,read,load,canonical,digest,capability,freeze,rows


def enrich(assets,predictions,industry,registry,bindings,as_of):
    observations={r["id"]:r for r in predictions}
    overlays={r["asset"]:r for r in industry}
    if len(overlays)!=len(industry) or len(observations)!=len(predictions):
        raise ValueError("Duplicate join key")
    if {r["id"] for r in assets}!=set(observations) or not set(overlays)<=set(observations):
        raise ValueError("Broken join")
    for x in assets:
        row=overlays.get(x["id"],{})
        if row and (row["path"],row["line"])!=(x["path"],x["line"]):raise ValueError("Incorrect source location")
        candidates=[r for r in bindings if r["id"]==x["id"] and r["commit"]==x["commit"]
                    and r["source_sha256"]==x["source_sha256"] and r.get("source")]
        attestation=candidates[0] if len(candidates)==1 else {}
        provider=attestation.get("provider",x["provider"])
        version=attestation.get("version")
        yield dict(x,provider=provider,version=version,provider_evidence=attestation.get("source"),
                   capability=capability(registry,provider,version,as_of),
                   key_provenance=attestation.get("key_provenance"),
                   evidence=observations[x["id"]],industry=row,review_required=True)


def holdout_allowed(new,prior,historical):
    from .dataset import family
    used={family(x["repository"].replace("/","__")) for x in prior+historical}
    hashes={x["source_sha256"] for x in prior+historical}
    return bool(new) and all(x["source_sha256"] and x["repository"] and
           family(x["repository"].replace("/","__")) not in used and x["source_sha256"] not in hashes for x in new)


def build(folder):
    config=read(Path(sys.argv[1])) if len(sys.argv)>1 else {}
    if not folder.is_relative_to(OUT) or folder.resolve().parent!=OUT.resolve():
        raise ValueError("Use a new local version name")
    manifest=read(OUT/REV/"manifest.json")
    for name,sha in manifest["hashes"].items():
        if digest((OUT/REV/name).read_bytes())!=sha:raise ValueError("D71 drift")
    registry=read(Path(config["registry"])) if "registry" in config else read(OUT/REV/"providers.json")
    combined=list(enrich(load("assets"),load("predictions"),read(OUT/"vault-enrichment.json"),
                         registry,config.get("bindings",[]),date.fromisoformat(config.get("as_of","2026-12-24"))))
    replay=rows(STUDY/"D75_REPLAY.csv")
    if len(replay)!=57 or manifest["engine"]!=ENGINE:raise ValueError("Replay incomplete")
    # Only reviewer portal exports from finalized rounds can be imported for later review.
    data=b"".join(canonical(r)+b"\n" for r in combined)
    summary=dict(dataset=REV,engine=ENGINE,assets=len(combined),digest=digest(data),
                 attached_capabilities=sum(bool(x["capability"]) for x in combined),
                 known_provenance=sum(bool(x["key_provenance"]) for x in combined),
                 enriched=sum(bool(x["industry"]) for x in combined),
                 proposed=sum(bool(x["industry"].get("proposal")) for x in combined),
                 holdout=0,ml_predictions_promoted=0,registry_hash=digest(canonical(registry)),
                 manifest_hash=digest(canonical(manifest)))
    freeze(folder,{"assets.jsonl":data,"summary.json":canonical(summary),"registry.json":canonical(registry)})
    if not config:
        (STUDY/"D75_JOIN.json").write_bytes(canonical(summary)+b"\n")
    print(summary)


if __name__=="__main__":
    build(OUT/(sys.argv[2] if len(sys.argv)>2 else "industry-v1"))
