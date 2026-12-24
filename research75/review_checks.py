import base64, re, tempfile, unittest, json
from pathlib import Path
from research75.review import create_app, USERS, agreement, generate_password_hash

class TestReview(unittest.TestCase):
    def test_agreement(self):
        self.assertIsNone(agreement([])["raw"])
        self.assertIsNone(agreement([("a","a")])["kappa"])
        self.assertAlmostEqual(agreement([("a","a"),("b","b")])["kappa"],1)

    def test_workflow(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            app=create_app(root,[dict(id="one",path="sample",code="<script>",line=2,column=3,commit="abc",prediction="secretprediction")],
                           {u:generate_password_hash(u,method="pbkdf2:sha256:1000") for u in USERS})
            c=app.test_client()
            def req(i,post=None,url="/"):
                header="Basic "+base64.b64encode((USERS[i]+":"+USERS[i]).encode()).decode()
                return c.open(url,base_url="http://127.0.0.1:8752",headers={"Authorization":header},
                             method="GET" if post is None else "POST",data=post)
            self.assertEqual(req(0,{}).status_code,403)
            self.assertIn(b"Waiting",req(2).data)
            for i in range(3):
                body=req(i).data
                self.assertNotIn(b"secretprediction",body)
                self.assertNotIn(b"<script>",body)
                self.assertEqual(b"opinion0" in body,i==2)
                token=re.search(b'name=csrf value="([^"]+)"',body)[1].decode()
                data=dict(csrf=token,id="one",presence="yes",operation="parse",role="unknown" if i else "signature",reason="opinion"+str(i))
                self.assertEqual(req(i,data).status_code,303)
                self.assertEqual(req(i,data).status_code,409)
                self.assertEqual(req(i,data,"/freeze").status_code,303 if i==2 else 403)
            result=json.loads((root/"frozen.json").read_bytes())
            self.assertEqual(result["disagreements"],["one"])
            self.assertEqual(len(result["history"]),3)
            self.assertEqual(result["metrics"]["role"]["raw"],0)

if __name__=="__main__": unittest.main()
