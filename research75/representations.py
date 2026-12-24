"""Frozen contextual embeddings. No network, target execution or model repository code."""
import hashlib, os, sys, time, subprocess
from pathlib import Path
os.environ.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",USE_TF="0",TOKENIZERS_PARALLELISM="false",OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1")
from scripts.fetch_d74 import PINS
from .dataset import OUT, digest, canonical, load


def encode(name):
    import torch
    import numpy as np
    from transformers import RobertaModel, RobertaTokenizer
    from .models import normalized
    torch.set_num_threads(2)
    path=Path("runtime/d75-models")/name
    if (path/"revision.txt").read_text()!=PINS[name]:raise ValueError("Wrong revision")
    with (path/"pytorch_model.bin").open("rb") as src:
        if hashlib.file_digest(src,"sha256").hexdigest()!=(path/"weights.sha256").read_text():raise ValueError("Changed weights")
    tokenizer=RobertaTokenizer.from_pretrained(str(path),local_files_only=True)
    model,info=RobertaModel.from_pretrained(str(path),local_files_only=True,weights_only=True,output_loading_info=True)
    if any("pooler" not in k for k in info["missing_keys"]) or info["mismatched_keys"]:raise ValueError(info)
    model.eval()
    texts=[normalized(c["source"]) for c in load("synthetic") if c["accounting"]=="evaluated"]
    cache={}
    with torch.inference_mode():
        for text in sorted(set(texts)):
            tokens=tokenizer.tokenize(text)[:250]
            prefix=["<s>","<encoder-only>","</s>"] if name=="unixcoder-base" else ["<s>"]
            ids=tokenizer.convert_tokens_to_ids(prefix+tokens+["</s>"])
            out=model(input_ids=torch.tensor([ids])).last_hidden_state[0,len(prefix):-1]
            cache[text]=out.mean(dim=0).numpy()
    array=np.stack([cache[x] for x in texts])
    if array.shape!=(68,768) or not np.isfinite(array).all():raise ValueError("Invalid vectors")
    np.save(OUT/(name+".npy"),array,allow_pickle=False)
    print(name,array.shape,flush=True)


if __name__=="__main__":
    if len(sys.argv)>1:encode(sys.argv[1])
    else:
        for name in PINS:
            for attempt in range(180):
                if (Path("runtime/d75-models")/name/"revision.txt").exists():break
                time.sleep(5)
            subprocess.run([sys.executable,"-m","research75.representations",name],check=True)
        from .models import run,np
        run("74",{k:np.load(OUT/(k+".npy"),allow_pickle=False) for k in PINS})
