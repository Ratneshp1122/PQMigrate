"""Minority language files must participate in directory scans."""
import json
import subprocess
import sys
from pathlib import Path
import pytest
from pqc_migration_tool.scanner.go_scanner import detect_primary_language

@pytest.mark.parametrize('python_count,go_count,expected', [(8,1,'mixed'),(1,8,'mixed'),(1,0,'python'),(0,1,'go'),(0,0,'unknown')])
def test_language_dispatch_counts(tmp_path, python_count, go_count, expected):
    for i in range(python_count): (tmp_path/f'p{i}.py').write_text('import hashlib\n')
    for i in range(go_count): (tmp_path/f'g{i}.go').write_text('package fixture\nimport "crypto/md5"\n')
    assert detect_primary_language(str(tmp_path)) == expected

def test_cli_scans_minority_go_files(tmp_path):
    source=tmp_path/'source';source.mkdir()
    for i in range(8): (source/f'p{i}.py').write_text('import hashlib\n')
    (source/'minority.go').write_text('package fixture\nimport "crypto/md5"\n')
    output=tmp_path/'report.json'
    cli=Path(__file__).resolve().parents[1]/'cli.py'
    result=subprocess.run([sys.executable,str(cli),'scan',str(source),'--format','json','--output',str(output),'--quiet'],capture_output=True)
    assert result.returncode in (0,1), result.stderr
    report=json.loads(output.read_text())
    assert report['files_scanned']==9
    assert any(r['finding']['location']['file_path'].endswith('minority.go') for r in report['records'])
