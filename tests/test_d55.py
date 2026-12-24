from worker.wrappers import wrapper_edges

def test_wrappers():
    src="def run(k): return k.sign(data)\nrun(key)"
    assert len(list(wrapper_edges("a.py",src,[(1,"site")])))==2
    assert not list(wrapper_edges("a.py",src+"\nrun=other",[(1,"site")]))
