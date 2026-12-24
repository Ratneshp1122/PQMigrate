import unittest as u
from lab100.industry import ingest,stamp,schedule,build,transition
from research80.hybrid import combine
from lab100.policy import plan,CHECKS,preview,gate,REQUIRED
from lab100.evaluation import research_gate,evaluate
from pathlib import Path

class Checks(u.TestCase):
    def setUp(self):
        self.s={"svc":dict(owner="app",platform="ops",library="lib",provider="prov",algorithm="PS256",issuers=["issuer"],
                  compatible=True,rollback=True,refs=["id"],version="v1",exposure="public",retention_days=0)}
        self.i={"issuer":dict(owner="vendor",rollback=True,ready=True)}
        self.r=dict(service="svc",issuer="issuer",count=4,alg="PS256",start="2026-12-01T01:00:00Z",end="2026-12-01T02:00:00Z")
        self.t="2026-12-02T01:00:00Z"

    def events(self,*rows):
        return ingest(rows,self.s,self.i,stamp(self.t))

    def test_protection(self):
        for x in [dict(token="raw"),dict(service="a.b.c"),dict(count=True),dict(issuer="a.b.c"),dict(end="2027-01-01T00:00:00Z"),dict(alg="none")]:
            with self.assertRaises(ValueError):self.events(dict(self.r,**x))
        self.assertEqual(len(self.events(self.r,self.r)),1)
        with self.assertRaises(ValueError):self.events(self.r,dict(self.r,count=1))
        with self.assertRaises(ValueError):self.events(self.r,dict(self.r,end="2026-12-01T02:05:00Z"))

    def test_import(self):
        from lab100.aggregate import process,unique
        with self.assertRaises(ValueError):unique([("alg","a"),("alg","b")])
        config=dict(services={"svc-X":dict(self.s["svc"],issuers=["issuer-X"])},issuers={"issuer-X":self.i["issuer"]})
        rows=[dict(self.r,service="svc-X",issuer="issuer-X")]
        first=process(config,rows,self.t)
        self.assertEqual(first,process(config,rows,self.t,first))
        self.assertFalse(process(config,rows,"2026-12-03T00:00:00Z",first)["reopen"])
        for subsequent in ([],rows):
            self.assertEqual(process(config,subsequent,"2026-12-22T00:00:00Z",first)["reopen"][0]["state"],"open")

    def test_order(self):
        result=build(self.s,self.i,self.events(self.r))
        order=result["plan"]["order"]
        self.assertLess(order.index("verify/svc"),order.index("issue/issuer"))
        self.assertEqual(result["plan"]["tasks"]["issue/issuer"]["owner"],"vendor")
        self.assertEqual(result["plan"]["tasks"]["verify/svc"]["owner"],"app")
        self.s["svc2"]=dict(self.s["svc"],compatible=False)
        more=build(self.s,self.i,self.events(self.r,dict(self.r,service="svc2")))["plan"]
        self.assertNotIn("issue/issuer",more["order"])
        self.assertGreater(more["tasks"]["provider/prov"]["impact"],4)
        self.i["issuer"]["ready"]=False
        self.assertIn("issuer pending",build(self.s,self.i,[])["plan"]["tasks"]["issue/issuer"]["blockers"])

    def test_evidence(self):
        good=build(self.s,self.i,self.events(self.r))["matrix"][0]
        for stream in [[],self.events(dict(self.r,issuer=None)),self.events(self.r,dict(self.r,alg="RS256"))]:
            r=build(self.s,self.i,stream)
            self.assertNotIn("issue/issuer",r["plan"]["order"])
            self.assertNotEqual(good["fingerprint"],r["matrix"][0]["fingerprint"])
        self.t="2026-12-20T01:00:00Z"
        self.assertTrue(self.events(self.r)[0]["stale"])

    def test_lifecycle(self):
        x=transition(None,"open","a","reason",self.t,"v1")
        y=transition(x,"reviewed","a","reason","2026-12-03T00:00:00Z","v1")
        for f in ["v1","v2"]:
            with self.assertRaises(ValueError):transition(y,"verified","a","reason","2026-12-04T00:00:00Z",f)
        self.assertEqual(transition(y,"open","a","drift","2026-12-04T00:00:00Z","v2")["state"],"open")

    def test_cycles(self):
        tasks={i:dict(issues=[],owner="team",rollback=True) for i in "abcd"}
        p=schedule(tasks,[("a","b"),("b","a"),("b","c")])
        self.assertEqual(p["order"],["d"])
        self.assertEqual(p["cycles"],[["a","b"]])

    def test_hybrid(self):
        self.assertEqual(combine("mac","signature",1,.5)["reported_role"],"mac")
        self.assertEqual(combine("unknown","signature",1,.95)["hint"],"signature")
        for o,c in [(True,False),(False,True)]:
            self.assertIsNone(combine("unknown","signature",1,.5,o,c)["hint"])

    def test_policy(self):
        caps=dict.fromkeys(CHECKS,True)
        for x in CHECKS:
            self.assertFalse(plan("RSA","signature",{**caps,x:None})["preview"])
        for role in ("encryption","key_transport","unknown","key_establishment"):
            self.assertFalse(plan("RSA",role,caps)["preview"])
        with self.assertRaises(ValueError):preview("malformed","",plan("RSA","signature",caps))
        for x in REQUIRED:
            self.assertFalse(gate({**dict.fromkeys(REQUIRED,True),x:1})["eligible_for_manual_application"])

    def test_evaluation(self):
        row=dict(repository="r",commit="a",path="x",line=1,column=0,id="1",family="f",source_sha256="s",split="unseen",
            independent_blinded_humans=True,reviewers=["a","b"],adjudicator="c",audit_ref="e",present=True,detected=True,failed=False,
            answer="signature",gold="signature",advised=False,category="rsa")
        second=dict(row,id="2",repository="q",family="g",failed=True,detected=False,answer=None,source_sha256="other")
        for exposed in [{"f"},{"s"},{"q"}]:
            with self.assertRaises(ValueError):evaluate([row,second],exposed,["1","2"])
        r=evaluate([row,second],set(),["1","2"])
        self.assertEqual(r["overall"]["recall"],.5)
        self.assertFalse(research_gate(r,1)["passed"])
        self.assertFalse(research_gate(None,1)["passed"])
