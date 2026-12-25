from scripts.d150_ci import regressions
def test_ci():
    row=dict(repository='r',lost=0,changed=0,missing_sites=0,new_errors=0,matched=True)
    assert not regressions([row]) and regressions([dict(row,lost=1)])
