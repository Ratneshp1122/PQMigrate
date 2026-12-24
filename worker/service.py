"""Independent leased worker. Default: durable DB queue over authenticated HTTP.
Set AMQP_URL to consume RabbitMQ notifications; DB claims remain the ownership authority.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import urllib.request
import urllib.error

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def request(path, body):
    base = os.environ.get("API_URL", "http://127.0.0.1:8080").rstrip("/")
    token = os.environ.get("WORKER_TOKEN", "")
    if len(token) < 32:
        raise ValueError("WORKER_TOKEN must contain at least 32 characters")
    req = urllib.request.Request(base + "/internal/worker" + path, data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "X-Worker-Token": token}, method="POST")
    with urllib.request.urlopen(req, timeout=20) as response:
        data = response.read()
        return json.loads(data) if data else None


def checkout(targets, job, folder, private=False, mount=Path("/sources/private")):
    matches = [t for t in targets if t["id"] == job["target_id"]]
    if len(matches) != 1:
        raise PermissionError("Missing or duplicate checkout")
    target = matches[0]
    source = (folder / target["path"]).resolve(strict=True)
    inside = source.is_relative_to(mount.resolve())
    if private and not inside:
        raise PermissionError("Checkout outside private mount")
    if private or inside or "ownerId" in target:
        owner = target.get("ownerId")
        if type(owner) is not int or owner <= 0 or type(job.get("owner_id")) is not int or owner != job["owner_id"]:
            raise PermissionError("Owner mismatch")
    return source, target.get("businessContext", {})


def analysis_timeout():
    value = int(os.environ.get("ANALYSIS_TIMEOUT_SECONDS", "300"))
    if not 30 <= value <= 1800:
        raise ValueError("ANALYSIS_TIMEOUT_SECONDS must be between 30 and 1800")
    return value


def analysis_environment():
    """The analysis subprocess must never inherit queue or acquisition credentials."""
    names = ("PATH", "SystemRoot", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "TMPDIR",
             "LANG", "LC_ALL", "TZ", "PRIVATE_ONLY")
    return {**{k: os.environ[k] for k in names if k in os.environ},
            "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1"}


def process_job(job):
    limit = analysis_timeout()
    scan_id, attempt = job["scan_id"], job["attempt_id"]
    artifacts = Path(os.environ.get("ARTIFACT_DIR", ROOT / "runtime" / "artifacts"))
    output = artifacts / str(scan_id) / attempt
    output.mkdir(parents=True, exist_ok=False)
    progress = {"stage": "ACQUIRING", "files": 0, "findings": 0}
    acquisition = None
    context = {}
    private = os.environ.get("PRIVATE_ONLY") == "true"
    if job.get("repository_url"):
        if private:
            raise PermissionError("Private catalog only")
        from worker.acquisition import acquire_repository
        source,metadata=acquire_repository(job["repository_url"],job.get("repository_ref"),output,
            lambda:request(f"/{scan_id}/progress",{"attempt_id":attempt,**progress}))
        acquisition=output/'acquisition.json'
        acquisition.write_text(json.dumps(metadata,indent=2),encoding='utf-8')
    else:
        catalog_file = Path(os.environ.get("TARGETS_FILE", ROOT / "deployment" / "targets.json")).resolve()
        targets = json.loads(catalog_file.read_text(encoding="utf-8"))["targets"]
        source, context = checkout(targets, job, catalog_file.parent, private,
                                   Path(os.environ.get("PRIVATE_CHECKOUT_ROOT","/sources/private")))
    command=[sys.executable,"-u",str(ROOT/"worker"/"scan_runner.py"),str(source),str(output)]
    if acquisition:command.append(str(acquisition))
    cache_dir = artifacts / "cache" / str(int(job.get("owner_id", 0)))
    cache_dir.mkdir(parents=True, exist_ok=True)
    child_env = analysis_environment()
    if not job.get("repository_url"):
        target = next(t for t in targets if t["id"] == job["target_id"])
        if target.get("keyMetadataFile"):
            if "ownerId" not in target:
                raise PermissionError("Metadata requires a named owner")
            child_env["PQMIGRATE_KEY_METADATA"]=str((catalog_file.parent/target["keyMetadataFile"]).resolve(strict=True))
        if target.get("sourceCommit"):
            acquisition=output/"acquisition.json"
            acquisition.write_text(json.dumps({"source_commit":target["sourceCommit"],"repository_url":target["sourceUrl"],"requested_ref":"operator-pinned snapshot"}))
            command.append(str(acquisition))
        if target.get("cbomFile"):
            if "ownerId" not in target:
                raise PermissionError("External inventory requires a named owner")
            child_env["PQMIGRATE_CBOM_FILE"] = str((catalog_file.parent / target["cbomFile"]).resolve(strict=True))
    child = subprocess.Popen(command,
        cwd=ROOT, stdout=subprocess.PIPE, stderr=(output / "worker.log").open("w", encoding="utf-8"),
        text=True, encoding="utf-8", env={**child_env, "PYTHONUTF8": "1",
            "PQMIGRATE_CACHE_DIR": str(cache_dir), "PQMIGRATE_BUSINESS_CONTEXT": json.dumps(context)})
    def consume():
        for line in child.stdout:
            try:
                event = json.loads(line)
                if event.get("stage"):
                    progress.update(event)
                    request(f"/{scan_id}/progress", {"attempt_id": attempt, **progress})
            except json.JSONDecodeError:
                pass
    pool = ThreadPoolExecutor(max_workers=1)
    try:
        reader = pool.submit(consume)
        started = time.monotonic()
        while child.poll() is None:
            if reader.done():
                reader.result()
            if time.monotonic() - started > limit:
                raise TimeoutError(f"Analysis exceeded {limit} second limit")
            time.sleep(2)
            request(f"/{scan_id}/progress", {"attempt_id": attempt, **progress})
        reader.result(timeout=20)
        if child.returncode:
            raise RuntimeError("Analysis process failed; inspect the retained worker log")
        body = {"attempt_id": attempt, "report": json.loads((output / "report.json").read_text(encoding="utf-8")),
                "provenance": json.loads((output / "provenance.json").read_text(encoding="utf-8")),
                "exports": {fmt: json.loads((output / f"report.{fmt}.json").read_text(encoding="utf-8")) for fmt in ("sarif", "cbom")}}
        for retry in range(3):
            try:
                request(f"/{scan_id}/complete", body)
                break
            except (OSError, urllib.error.HTTPError):
                if retry == 2:
                    raise
                time.sleep(1)
        print(f"scan={scan_id} accepted findings={body['report']['total_findings']}", flush=True)
    finally:
        if child.poll() is None:
            child.kill()
            child.wait(timeout=10)
        pool.shutdown(wait=True, cancel_futures=True)


def handle(scan_id=None):
    job = request("/claim", {} if scan_id is None else {"scan_id": scan_id})
    if not job:
        return False
    try:
        process_job(job)
    except Exception as exc:
        try:
            request(f"/{job['scan_id']}/fail", {"attempt_id": job["attempt_id"], "reason": f"{type(exc).__name__}: {exc}"})
        except Exception:
            pass  # A cancelled or expired attempt must not overwrite its successor.
        print(f"scan={job['scan_id']} failed: {type(exc).__name__}", flush=True)
    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    if os.environ.get("AMQP_URL") and not args.once:
        import pika
        connection = pika.BlockingConnection(pika.URLParameters(os.environ["AMQP_URL"]))
        channel = connection.channel()
        channel.queue_declare(queue="pqmigrate.scans", durable=True)
        channel.basic_qos(prefetch_count=1)
        # basic_get keeps heartbeats alive while the child scan is running in another thread.
        with ThreadPoolExecutor(max_workers=1) as pool:
            while True:
                method, _, body = channel.basic_get("pqmigrate.scans", auto_ack=False)
                if method:
                    future = pool.submit(handle, int(body))
                    while not future.done():
                        connection.process_data_events(time_limit=1)
                    future.result()
                    channel.basic_ack(method.delivery_tag)
                else:
                    connection.process_data_events(time_limit=1)
                    time.sleep(1)
    else:
        while True:
            try:
                found = handle()
            except (OSError, urllib.error.HTTPError) as exc:
                print(f"API unavailable: {type(exc).__name__}", flush=True)
                found = False
            if args.once:
                break
            if not found:
                time.sleep(2)


if __name__ == "__main__":
    main()
