"""Internal report worker. Receives aggregate reports only. No stored source or bearer tokens."""
from pathlib import Path
from contextlib import closing
import hashlib,json,time,uuid,os,logging,sys
import psycopg,jwt
from psycopg.types.json import Jsonb
from prometheus_client import Counter,Histogram,start_http_server
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

provider=TracerProvider()
if os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT"):
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
trace=provider.get_tracer("pqmigrate.reports")
jobs=Counter("pqmigrate_reports","Report jobs",["stage"])
elapsed=Histogram("pqmigrate_processing_seconds","Report processing seconds")
sites=Counter("pqmigrate_sites","Processed sites",["state"])

def identity(token,public,issuer,audience,action):
    required=["iss","aud","sub","exp","iat","tenant","amr","roles"]
    claims=jwt.decode(token,public,algorithms=["RS256"],audience=audience,issuer=issuer,options={"require":required})
    role={"history":"reader","submit":"operator","retention":"admin"}[action]
    if (not issuer.startswith("https://") or not audience or type(claims["tenant"])!=str or not claims["tenant"]
        or type(claims["amr"])!=list or "mfa" not in claims["amr"] or type(claims["roles"])!=list or role not in claims["roles"]):
        raise PermissionError("Insufficient authorization")
    return claims["tenant"]

def sha(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def event(c,tenant,key,stage):
    c.execute("INSERT INTO journal(tenant,job,event) VALUES(%s,%s,%s)",(tenant,key,stage))
    jobs.labels(stage).inc()

def submit(c,tenant,snapshot,engine,limit=100):
    with c.transaction():
        c.execute("SELECT pg_advisory_xact_lock(hashtext(%s))",(tenant,))
        old=c.execute("SELECT id FROM evidence_job WHERE tenant=%s AND snapshot=%s AND engine=%s",(tenant,snapshot,engine)).fetchone()
        if old:return old[0]
        if c.execute("SELECT count(*) FROM evidence_job WHERE tenant=%s AND stage IN ('queued','running')",(tenant,)).fetchone()[0]>=limit:
            raise BufferError("Queue full")
        key=c.execute("INSERT INTO evidence_job(tenant,snapshot,engine) VALUES(%s,%s,%s) RETURNING id",(tenant,snapshot,engine)).fetchone()[0]
        event(c,tenant,key,"queued")
        return key

def claim(c,tenant):
    with c.transaction():
        for key, in c.execute("""UPDATE evidence_job SET stage='dead',ticket=null WHERE tenant=%s AND stage='running'
            AND lease<=now() AND attempts>=3 RETURNING id""",(tenant,)).fetchall():
            event(c,tenant,key,"dead")
        row=c.execute("""UPDATE evidence_job SET attempts=attempts+1,stage='running',
            ticket=%s,lease=now()+interval '90 seconds' WHERE id=(
            SELECT id FROM evidence_job WHERE tenant=%s AND (stage='queued' OR (stage='running' AND lease<=now()))
            ORDER BY id FOR UPDATE SKIP LOCKED LIMIT 1) RETURNING id,ticket,snapshot,engine""",(uuid.uuid4(),tenant)).fetchone()
        if row:event(c,tenant,row[0],"running")
        return row

def finish(c,tenant,job,data):
    key,ticket,snapshot,engine=job
    with c.transaction(),trace.start_as_current_span("report.finish") as span,elapsed.time():
        if data is not None and (sha([engine,data])!=snapshot or set(data)!={"sites","answered"} or
                any(type(v)!=int for v in data.values()) or not 0<=data["answered"]<=data["sites"]):
            raise ValueError("Aggregate mismatch")
        stage="done" if data is not None else "queued"
        row=c.execute("""UPDATE evidence_job SET stage=CASE WHEN %s='queued' AND attempts>=3 THEN 'dead' ELSE %s END,
            lease=null,ticket=null WHERE tenant=%s AND id=%s AND ticket=%s AND stage='running' AND lease>clock_timestamp()
            RETURNING stage""",(stage,stage,tenant,key,ticket)).fetchone()
        if not row:raise ValueError("Expired lease")
        if data is not None:
            digest=sha(data)
            c.execute("INSERT INTO artifact VALUES(%s,%s,%s) ON CONFLICT DO NOTHING",(tenant,digest,Jsonb(data)))
            c.execute("INSERT INTO receipt VALUES(%s,%s,%s)",(key,tenant,digest))
            sites.labels("answered").inc(data["answered"])
            sites.labels("unresolved").inc(data["sites"]-data["answered"])
        event(c,tenant,key,row[0])
        span.set_attribute("job.id",key)
        logging.info(json.dumps(dict(job=key,stage=row[0],trace=format(span.get_span_context().trace_id,"032x"))))
        return row[0]

def history(c,tenant,cursor=2**63-1,limit=50):
    if not 0<limit<=100:raise ValueError("Page limit")
    return c.execute("""SELECT j.id,j.stage,j.engine,a.data FROM evidence_job j
        LEFT JOIN receipt r ON j.id=r.job AND j.tenant=r.tenant LEFT JOIN artifact a ON a.tenant=r.tenant AND a.digest=r.digest
        WHERE j.tenant=%s AND j.id<%s ORDER BY j.id DESC LIMIT %s""",(tenant,cursor,limit)).fetchall()

def prune(c,tenant,days):
    if days<1:raise ValueError("Retention")
    with c.transaction():
        for key, in c.execute("""DELETE FROM evidence_job WHERE tenant=%s AND stage='done'
            AND created<now()-make_interval(days=>%s) RETURNING id""",(tenant,days)).fetchall():
            event(c,tenant,key,"expired")
        c.execute("""DELETE FROM artifact a WHERE tenant=%s AND NOT EXISTS
            (SELECT 1 FROM receipt r WHERE r.tenant=a.tenant AND r.digest=a.digest)""",(tenant,))

def worker(c,tenant,folder,once=False):
    while True:
        job=claim(c,tenant)
        if job:
            try:
                with trace.start_as_current_span("report.process"):
                    p=folder/(job[2]+".json")
                    if len(job[2])!=64 or not all(i in "0123456789abcdef" for i in job[2]) or p.is_symlink() or p.stat().st_size>4096:
                        raise ValueError("Bad input")
                    finish(c,tenant,job,json.loads(p.read_bytes()))
            except (OSError,ValueError):
                finish(c,tenant,job,None)
        elif not once:time.sleep(1)
        if once:return

def main():
    logging.basicConfig(level=logging.INFO,format="%(message)s")
    env=os.environ
    command=sys.argv[1]
    with psycopg.connect(Path(env["DSN_FILE"]).read_text().strip(),autocommit=True) as c:
        if command=="init":
            c.execute(Path(__file__).with_name("schema.sql").read_text())
            return
        folder=Path(env.get("SPOOL","/spool"))
        if command=="worker":
            start_http_server(9108,addr=env.get("METRIC_BIND","127.0.0.1"))
            worker(c,env["TENANT"],folder)
            return
        tenant=identity(sys.stdin.readline().strip(),Path(env["IDP_KEY"]).read_bytes(),env["ISSUER"],env["AUDIENCE"],command)
        if command=="submit":
            report=json.loads(Path(sys.argv[2]).read_bytes())
            evidence=[r["finding"] for r in report["records"] if r["finding"]["operation"]!="unknown"]
            data=dict(sites=len(evidence),answered=sum(x["role"]!="unknown" for x in evidence))
            engine=sha([report["scanner_version"],report["rules_version"],report["scan_id"]])
            key=sha([engine,data])
            (folder/(key+".json")).write_text(json.dumps(data))
            print(submit(c,tenant,key,engine))
        elif command=="history":
            print(json.dumps(history(c,tenant,*map(int,sys.argv[2:]))))
        elif command=="retention":prune(c,tenant,int(sys.argv[2]))

if __name__=="__main__":main()
