from scripts.compare_d50 import guard
from worker.operation_ir import normalize
def test_empty():
    assert normalize([])=={"eligible":0,"answered":0}
    guard({}, {})
