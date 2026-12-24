"""Acquisition safety and actual-engine integration, separate from research accuracy."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]


def runner():
    spec=importlib.util.spec_from_file_location("live_runner",ROOT/"worker"/"scan_runner.py")
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_snapshot_hash_tracks_bytes_and_enforces_limit(tmp_path):
    module=runner()
    source=tmp_path/"input"; source.mkdir()
    (source/"a.py").write_text("x=1\n")
    first=module.snapshot(source,tmp_path/"one")
    (source/"a.py").write_text("x=2\n")
    second=module.snapshot(source,tmp_path/"two")
    assert first["snapshot_sha256"]!=second["snapshot_sha256"]
    import pytest
    with pytest.raises(ValueError,match="limit"):
        module.snapshot(source,tmp_path/"three",max_bytes=1)


def test_runner_emits_real_findings_source_evidence_and_parser_errors(tmp_path):
    source=tmp_path/"input"; source.mkdir()
    (source/"actual.py").write_text("import hashlib\nx=hashlib.md5(b'hello').digest()\n")
    (source/"broken.py").write_text("def broken(:\n")
    output=tmp_path/"out"
    result=subprocess.run([sys.executable,str(ROOT/"worker"/"scan_runner.py"),str(source),str(output)],capture_output=True,text=True,encoding="utf-8",timeout=30)
    assert result.returncode==0,result.stderr
    report=json.loads((output/"report.json").read_text(encoding="utf-8"))
    assert report["files_scanned"]==2
    assert report["errors"]==["broken.py: SyntaxError"]
    records=[r for r in report["records"] if r["finding"]["location"]["file_path"]=="actual.py"]
    assert records
    assert records[0]["source_evidence"]["lines"][0]=="import hashlib"
    assert len(records[0]["source_evidence"]["file_sha256"])==64
    assert (output/"report.sarif.json").is_file()
    assert (output/"report.cbom.json").is_file()
    progress=[json.loads(line) for line in result.stdout.splitlines()]
    assert progress[-1]["stage"]=="REPORTING"
    assert progress[-1]["files"]==2


def test_remote_revision_and_unsupported_languages_are_explicit(tmp_path):
    source=tmp_path/'repository';source.mkdir()
    (source/'Example.kt').write_text('class Example {}')
    meta=tmp_path/'acquisition.json'
    meta.write_text(json.dumps({'source_commit':'d'*40,'repository_url':'https://github.com/example/repo.git'}))
    output=tmp_path/'result'
    result=subprocess.run([sys.executable,str(ROOT/'worker'/'scan_runner.py'),str(source),str(output),str(meta)],capture_output=True,text=True,encoding='utf-8',timeout=30)
    assert result.returncode==0,result.stderr
    report=json.loads((output/'report.json').read_text(encoding='utf-8'))
    assert report['source_commit']=='d'*40
    assert report['files_scanned']==0
    assert any('Out-of-scope' in error and '.kt' in error for error in report['errors'])
    assert any('No supported Python, Go, Java or JavaScript' in error for error in report['errors'])
    provenance=json.loads((output/'provenance.json').read_text(encoding='utf-8'))
    assert provenance['source_commit']==report['source_commit']
