import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from d150_scan import rows,digest,work

def test_input_replay():
    assert len(rows())==54
    for row in rows():
        assert digest(work(row)/(row['commit']+'.tgz'))==row['archive']
