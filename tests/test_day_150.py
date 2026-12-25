import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from d150_gate import gate,load

def test_release():
    r=gate()
    assert r['engineering']=='passed' and r['commercial_beta']=='hold'
    assert load('D150_PORTFOLIO.json')['lab']['rollback']
