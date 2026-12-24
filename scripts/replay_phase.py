from pathlib import Path
import sys,subprocess,shutil
v=sys.argv[1]
if v not in ("60","70","70r","70s"): raise SystemExit("Choose 60, 70, 70r or 70s")
dest=Path("runtime/d"+v+"-engine")
dest.mkdir(exist_ok=False)
for folder in ("scanner","resolver","mapper","risk","report","schema","exporters","knowledge","worker"):
    shutil.copytree(folder,dest/folder,ignore=shutil.ignore_patterns("__pycache__"))
shutil.copy("__init__.py",dest)
code=Path("scripts/replay_d50.py").read_text("utf8").replace("d50-","d"+v+"-").replace("d42-","d50-").replace('"worker/scan_runner.py"',repr((dest/"worker/scan_runner.py").as_posix()))
if v in ("70r","70s"):
    code=code.replace("d50-", "d70r-" if v=="70s" else "d70-").replace("ThreadPoolExecutor(4)", "ThreadPoolExecutor(2)")
(dest/"replay.py").write_text(code,"utf8")
subprocess.run([sys.executable,str(dest/"replay.py")],check=True)
subprocess.run([sys.executable,"scripts/gate_d70.py",v],check=True)
