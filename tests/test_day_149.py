from scripts.d149_review import assessment
import pytest
def test_no_gold():
    assert not assessment([],[],set())['passed']
    with pytest.raises(ValueError):assessment([dict(repository='LetSenCrypt/boulder')],[],set())
