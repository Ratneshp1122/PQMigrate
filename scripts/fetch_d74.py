"""Download pinned public model data only. Never send repository contents."""
from pathlib import Path
import json, hashlib, urllib.request, shutil, time

PINS={"codebert-base":"3b0952feddeffad0063f274080e3c23d75e7eb39",
      "graphcodebert-base":"2b0488a7bb0eefc7041f1bb2cad1ab26b0da269d",
      "unixcoder-base":"5604afdc964f6c53782a6813140ade5216b99006"}


def fetch(name,rev):
    root=Path("runtime/d75-models")/name
    root.mkdir(parents=True,exist_ok=True)
    meta=json.load(urllib.request.urlopen(f"https://huggingface.co/api/models/microsoft/{name}/revision/{rev}?blobs=true",timeout=50))
    assert meta["sha"]==rev
    for f in meta["siblings"]:
        key=f["rfilename"]
        if key not in {"vocab.json","config.json","merges.txt","pytorch_model.bin","tokenizer_config.json","special_tokens_map.json"}:
            continue
        dest=root/key
        if not dest.exists() or dest.stat().st_size!=f["size"]:
            with urllib.request.urlopen(f"https://huggingface.co/microsoft/{name}/resolve/{rev}/{key}",timeout=120) as src, dest.open("wb") as out:
                shutil.copyfileobj(src,out,1024*1024)
        with dest.open("rb") as src:
            digest=hashlib.file_digest(src,"sha256").hexdigest()
        if key=="pytorch_model.bin":
            if f["lfs"]["sha256"]!=digest: raise ValueError("Weight integrity failure")
            (root/"weights.sha256").write_text(digest)
        print(name,key,dest.stat().st_size,flush=True)
    (root/"revision.txt").write_text(rev)


if __name__=="__main__":
    for name,rev in PINS.items():
        for attempt in range(3):
            try:
                fetch(name,rev)
                break
            except Exception as exc:
                print(name,type(exc).__name__,str(exc)[:90],flush=True)
                time.sleep(3)
