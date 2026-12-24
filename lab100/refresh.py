"""D93 controlled before/after comparison using the actual worker on isolated source."""
from .incremental import update
from pathlib import Path
import tempfile,json,subprocess,sys,os
from worker.service import analysis_environment

def analyze(files,scope):
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        src=root/"src"
        src.mkdir()
        for key in scope:
            if not key.isidentifier():raise ValueError("Flat Python modules only")
            (src/(key+".py")).write_text(files[key])
        subprocess.run([sys.executable,"worker/scan_runner.py",str(src),str(root/"out")],env={**analysis_environment(),
            "PQMIGRATE_CACHE_DIR":d,"PRIVATE_ONLY":"true"},stdout=subprocess.DEVNULL,timeout=90,check=True)
        report=json.loads((root/"out/report.json").read_bytes())
        if report["errors"]:raise ValueError("Incomplete worker run")
        results={m:[] for m in scope}
        for record in report["records"]:
            f=record["finding"]
            loc=f["location"]
            results[Path(loc["file_path"]).stem].append([loc["line_number"],f["operation"],f["role"],f["primitive_name"]])
        return results

if __name__=="__main__":
    src=Path("lab100/fixture.py").read_text()
    if not update({"fixture":src},{"fixture":src},{"fixture":[]},lambda *_:{"fixture":[]})[1]["full"]:
        raise ValueError("Expected full refresh on provider-local imports")
    src="""from cryptography.hazmat.primitives.asymmetric import rsa
def sign(key: rsa.RSAPrivateKey, message, padding, algorithm):
    return key.sign(message, padding, algorithm)
"""
    files={"keys":src,"wrapper":"from keys import sign","client":"import wrapper","isolated":"import hashlib\nhashlib.sha256(data)"}
    new=dict(files,keys=src.replace("key: rsa.RSAPrivateKey","key"))
    cache=analyze(files,files)
    result,log=update(files,new,cache,analyze)
    full=analyze(new,new)
    if result!=full or cache==full or len(log["invalidated"])!=3:raise ValueError("Refresh mismatch")
    log.update(equal_to_full=True,before=cache,after=full)
    Path("docs/research/study44/D93_REFRESH.json").write_text(json.dumps(log,indent=2))
    print(log["invalidated"])
