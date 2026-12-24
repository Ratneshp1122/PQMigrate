"""Run only on a disposable PostgreSQL instance created by dbtest.sh."""
import os, time, tempfile, unittest, subprocess
from concurrent.futures import ThreadPoolExecutor
from cryptography.hazmat.primitives.asymmetric import rsa
from .ops import *

class Control(unittest.TestCase):
    def test_authorize(self):
        key=rsa.generate_private_key(65537,2048)
        now=int(time.time())
        claims=dict(iss="https://id.example",sub="researcher",aud="reports",iat=now,exp=now+60,
                    amr=["mfa"],tenant="demo",roles=["reader"])
        def authenticate(change):
            token=jwt.encode(dict(claims,**change),key,algorithm="RS256")
            return identity(token,key.public_key(),claims["iss"],"reports","history")
        self.assertEqual(authenticate({}),"demo")
        for change in [dict(roles=["operator"]),dict(amr=["password"]),dict(aud="bad"),dict(iss="bad"),dict(exp=now-10)]:
            with self.assertRaises((PermissionError,jwt.InvalidTokenError)):authenticate(change)

    def test_postgres(self):
        host=os.environ["PGHOST"]
        self.assertTrue(host.startswith("/tmp/pqmigrate-db."))
        with psycopg.connect("",autocommit=True) as c:
            ddl=Path(__file__).with_name("schema.sql").read_text()
            c.execute(ddl)
            payload=dict(sites=5,answered=3)
            sid=sha(["engine",payload])
            key=submit(c,"a",sid,"engine")
            self.assertEqual(key,submit(c,"a",sid,"engine"))
            self.assertFalse(history(c,"b"))
            with self.assertRaises(BufferError):submit(c,"a","second","engine",1)
            job=claim(c,"a")
            c.execute("UPDATE evidence_job SET lease=now()-interval '1 minute'")
            taken=claim(c,"a")
            with self.assertRaises(ValueError):finish(c,"a",job,payload)
            with self.assertRaises(ValueError):finish(c,"b",taken,payload)
            self.assertEqual(finish(c,"a",taken,payload),"done")
            submit(c,"a",sha(["v2",payload]),"v2")
            finish(c,"a",claim(c,"a"),payload)
            self.assertEqual(c.execute("SELECT count(*) FROM artifact").fetchone()[0],1)
            self.assertEqual(history(c,"a",history(c,"a",limit=1)[0][0])[0][0],key)
            submit(c,"b","bad","engine")
            for expected in ["queued","queued","dead"]:
                self.assertEqual(finish(c,"b",claim(c,"b"),None),expected)
            self.assertIsNone(claim(c,"b"))
            with self.assertRaises(psycopg.Error):c.execute("DELETE FROM journal")
            with tempfile.TemporaryDirectory() as folder:
                def consume(_):
                    with psycopg.connect("",autocommit=True) as local:worker(local,"demo",Path(folder),True)
                import csv
                rows=list(csv.DictReader(Path("docs/research/study44/D80_REPLAY.csv").read_text().splitlines()))
                for r in rows:
                    if r["status"]!="matched":continue
                    d={k:int(r[k]) for k in ("sites","answered")}
                    e=sha(r)
                    h=sha([e,d])
                    (Path(folder)/(h+".json")).write_text(json.dumps(d))
                    submit(c,"demo",h,e)
                with ThreadPoolExecutor(3) as pool:list(pool.map(consume,range(44)))
                self.assertEqual(sum(x[1]=="done" for x in history(c,"demo")),44)
            c.execute("UPDATE evidence_job SET created=now()-interval '60 days' WHERE tenant='a'")
            prune(c,"a",30)
            self.assertFalse(history(c,"a"))
            c.execute(ddl)
            c.execute("BEGIN")
            c.execute("ALTER TABLE evidence_job ADD COLUMN experiment int")
            c.execute("ROLLBACK")
            subprocess.run(["pg_dump","-Fc","-f",host+"/backup"],check=True)
            subprocess.run(["createdb","restored"],check=True)
            subprocess.run(["pg_restore","-e","-d","restored",host+"/backup"],check=True)
            with psycopg.connect("dbname=restored",autocommit=True) as restored:
                for t in ("evidence_job","artifact","receipt","journal"):
                    q="SELECT * FROM "+t+" ORDER BY 1,2"
                    self.assertEqual(c.execute(q).fetchall(),restored.execute(q).fetchall())

if __name__=="__main__":unittest.main()
