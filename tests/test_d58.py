from worker.operation_ir import normalize
def test_metric():
    rows=[dict(finding=dict(detection_type="linked_operation",role="signature",primitive_name="RSA",confidence="direct",operation=op,location=dict(file_path="x.go",line_number=1,column=0))) for op in ["configure","sign"]]
    assert normalize(rows)=={"eligible":1,"answered":1}
    assert rows[1]["operation_ir"]["language"]=="go"
