import pytest
from scripts.compare_d50 import guard


def test_guard():
    known = {"role":"signature","confidence":"direct"}
    guard({1:known},{1:known,2:known})
    for after in ({},{1:dict(known,role="unknown")},{1:dict(known,confidence="inferred")}):
        with pytest.raises(ValueError):
            guard({1:known},after)
