from pqc_migration_tool.patcher.controlled import *
import pytest

def test_container():
    cmd=container_cmd(Path('.'))
    assert cmd[cmd.index('--network')+1]=='none' and '--read-only' in cmd
    assert all(cmd[i+1].endswith(':ro') for i,x in enumerate(cmd) if x=='-v')
