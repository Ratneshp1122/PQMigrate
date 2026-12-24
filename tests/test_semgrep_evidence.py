"""Failure accounting tests for external baseline evidence capture."""
import os
import sys
from pqc_migration_tool.experiments.run_semgrep_evidence import capture

def test_capture_retains_output_and_nonzero_status(tmp_path):
    r = capture([sys.executable, '-c', 'print("evidence"); raise SystemExit(3)'], tmp_path, 'failure', dict(os.environ), 10)
    assert r['status'] == 'completed' and r['exit_code'] == 3
    assert (tmp_path/'failure.stdout').read_text().strip() == 'evidence'

def test_capture_records_timeout(tmp_path):
    r = capture([sys.executable, '-c', 'import time; time.sleep(5)'], tmp_path, 'timeout', dict(os.environ), .1)
    assert r['status'] == 'timeout' and r['exit_code'] is None

def test_missing_engine_is_not_a_success(tmp_path):
    r = capture([str(tmp_path/'missing-engine')], tmp_path, 'missing', dict(os.environ), 10)
    assert r['status'] == 'launch_failure' and r['exit_code'] is None
    assert (tmp_path/'missing.stderr').read_bytes()
