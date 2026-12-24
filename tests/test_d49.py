from scripts.score_d49 import score


def test_accounting():
    def prediction(line,role):
        return {"finding":dict(detection_type="linked_operation", operation="sign",role=role,
                               location=dict(file_path="p",line_number=line))}
    gold=[dict(path="p",line=i,operation=o,role=r) for i,(o,r) in enumerate([
        ("sign","signature"),("verify","signature"),("none","none"),("sign","unknown")])]
    s=score(gold,dict(records=[prediction(0,"signature"),prediction(2,"signature"),prediction(3,"signature")],errors=["failure"]))
    assert (s["tp"],s["fp"],s["fn"],s["unsupported"])==(2,1,1,1)
    assert s["role_precision"]==1/3 and s["role_recall"]==.5
    assert score([],dict(records=[],errors=[]))["precision"] is None
