from pqc_migration_tool.patcher.controlled import *
import pytest

def test_contract():
    src=(LAB/'fixture.py').read_text()
    for code in (src,transform(src,digest(src))):
        assert {'pair','sign','verify'}<={n.name for n in ast.parse(code).body if isinstance(n,ast.FunctionDef)}
