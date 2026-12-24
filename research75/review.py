"""Local blinded reviewer portal. Run with python -m research75.review."""
import hashlib, json, random, secrets, sqlite3
from pathlib import Path
from contextlib import closing
from flask import Flask, abort, request, render_template_string, redirect, Response
from werkzeug.security import generate_password_hash, check_password_hash
from .dataset import OUT, load, canonical, digest, safe, snapshot, freeze

ROLES=("unknown","signature","key_establishment","key_transport","encryption","mac","hash","certificate_identity","authentication")
OPS=("unknown","sign","verify","generate","encrypt","decrypt","exchange","parse","hash","encapsulate","decapsulate")
PRESENCE=("uncertain","yes","no")
USERS=("reviewer-a","reviewer-b","adjudicator")
ROOT=OUT/"round1"
HTML="""<!doctype html><html lang=en><meta charset=utf-8><title>Source review</title>
<style>body{margin:4% auto;max-width:960px;font:17px system-ui;color:#293c32;background:#faf7ef}pre{overflow:auto;background:#e6e9de;padding:18px}label{display:block;margin:12px 0}button,select,textarea{padding:9px;font:inherit}textarea{width:94%}button{background:#294637;color:white;border:0}</style>
<h1>Source review · {{user}}</h1><p>{{done}} of {{total}} recorded · {{stage}}</p>
{% if case %}<p>{{case.path}} · line {{case.line}}, column {{case.column}} · {{case.commit[:12]}}</p>
<pre>{{case.code}}</pre>
<p>Label only the marked call. Do not infer intent from a name or key type alone. Mark a metadata-only inspection unknown unless a concrete certificate use is visible. Record evidence or uncertainty.</p>
{% if pair %}<p>Independent decisions</p>{% for x in pair %}<p>{{x[0:3]}} · {{x[3]}}</p>{% endfor %}{% endif %}
<form method=post><input type=hidden name=id value="{{case.id}}"><input type=hidden name=csrf value="{{csrf}}">
{% for key,items in fields.items() %}<label>{{key}} <select name="{{key}}">{% for x in items %}<option>{{x}}</option>{% endfor %}</select></label>{% endfor %}
<textarea name=reason placeholder="Source lines and rationale" required maxlength=2000></textarea>
<p><button>Record decision</button></p></form>{% else %}<p>{{message}}</p>
{% if ready %}<form method=post action="/freeze"><input type=hidden name=csrf value="{{csrf}}"><button>Freeze adjudicated dataset</button></form>{% endif %}{% endif %}</html>"""


def agreement(pairs):
    n=len(pairs)
    if not n:return dict(n=0,raw=None,kappa=None)
    raw=sum(a==b for a,b in pairs)/n
    expected=sum(sum(a==x for a,b in pairs)*sum(b==x for a,b in pairs) for x in set(a for a,b in pairs))/(n*n)
    return dict(n=n,raw=raw,kappa=(raw-expected)/(1-expected) if expected!=1 else None)


def prepare():
    from scripts.export_role_replay import production_candidate
    cases=[]
    for x in load("assets"):
        if x["repository"]!="hashicorp__vault" or not production_candidate(x["path"]):continue
        f=safe(snapshot(*x["scope"].split("/")),x["path"])
        raw=f.read_bytes()
        if digest(raw)!=x["source_sha256"]:raise ValueError("Changed source")
        lines=raw.decode("utf8").splitlines()
        n=x["line"]
        case={k:x[k] for k in ("id","path","line","column","commit","source_sha256")}
        case["code"]="\n".join(("> " if i==n else "  ")+str(i)+"  "+lines[i-1] for i in range(max(1,n-18),min(n+45,len(lines))+1))
        cases.append(case)
    if len(cases)!=84:raise ValueError("Review scope drift")
    freeze(ROOT,{"packet.json":canonical(cases)})
    return cases


def decisions(db):
    return {(user,uid):(a,b,c,d) for user,uid,a,b,c,d in db.execute("select user,id,presence,operation,role,reason from decisions")}


def report(db):
    labels=decisions(db)
    paired=[(v,labels["reviewer-b",i],i) for (u,i),v in labels.items() if u=="reviewer-a" and ("reviewer-b",i) in labels]
    return dict(metrics={k:agreement([(a[j],b[j]) for a,b,_ in paired]) for j,k in enumerate(("presence","operation","role"))},
                disagreements=[i for a,b,i in paired if a[:3]!=b[:3]],
                history=[list(row) for row in db.execute("select * from decisions order by rowid")])


def create_app(folder,cases,accounts):
    app=Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"]=16384
    packet={c["id"]:c for c in cases}
    if not packet or len(packet)!=len(cases):raise ValueError("Bad assignment")
    dbpath=folder/"history.db"
    with closing(sqlite3.connect(dbpath)) as db:
        db.executescript("""create table if not exists decisions(user text,id text,presence text,operation text,role text,reason text,ts text default current_timestamp,primary key(user,id));
        create table if not exists assignments(user text,id text,seq integer,primary key(user,id));""")
        for user in USERS:
            ids=list(packet)
            random.SystemRandom().shuffle(ids)
            db.executemany("insert or ignore into assignments values(?,?,?)",[(user,i,n) for n,i in enumerate(ids)])
        db.commit()
    tokens={u:secrets.token_hex(32) for u in USERS}

    @app.after_request
    def headers(res):
        res.headers["Cache-Control"]="no-store"
        res.headers["Content-Security-Policy"]="default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; form-action 'self'"
        return res

    @app.route("/",methods=["GET","POST"])
    @app.post("/freeze")
    def page():
        if request.host not in ("127.0.0.1:8752","localhost:8752"):abort(403)
        auth=request.authorization
        if not auth or auth.type!="basic" or auth.username not in USERS or not check_password_hash(accounts[auth.username],auth.password or ""):
            return Response("Sign in",401,{"WWW-Authenticate":'Basic realm="Local study"'})
        user=auth.username
        adjudicator=user==USERS[2]
        if request.method=="POST" and not secrets.compare_digest(tokens[user],request.form.get("csrf","")):abort(403)
        with closing(sqlite3.connect(dbpath)) as db:
            db.execute("begin immediate")
            labels=decisions(db)
            ids=[i for i, in db.execute("select id from assignments where user=? order by seq",(user,))]
            if set(ids)!=set(packet):abort(409)
            todo=[i for i in ids if (user,i) not in labels]
            blind=any((u,i) not in labels for u in USERS[:2] for i in ids)
            frozen=(folder/"frozen.json").exists()
            ready=adjudicator and not todo and not blind and not frozen
            current=todo[0] if todo and not (adjudicator and blind) and not frozen else None
            if request.method=="POST":
                if request.path=="/freeze":
                    if not ready:abort(403)
                    result=report(db)
                    result["packet_hash"]=digest(canonical(cases))
                    result["final"]={i:labels[user,i] for i in sorted(ids)}
                    raw=canonical(result)
                    freeze(folder,{"frozen.json":raw,"frozen.sha256":digest(raw).encode()})
                else:
                    if not current or request.form.get("id")!=current:abort(409)
                    p,o,r,n=[request.form.get(k,"").strip() for k in ("presence","operation","role","reason")]
                    if p not in PRESENCE or o not in OPS or r not in ROLES or not 3<=len(n)<=2000:abort(400)
                    if p!="yes" and (o!="unknown" or r!="unknown"):abort(400)
                    db.execute("insert into decisions(user,id,presence,operation,role,reason) values(?,?,?,?,?,?)",(user,current,p,o,r,n))
                    db.commit()
                return redirect("/",303)
            return render_template_string(HTML,case=packet.get(current),user=user,done=len(ids)-len(todo),total=len(ids),
                    stage="Adjudication" if adjudicator else "Blind review",fields=dict(presence=PRESENCE,operation=OPS,role=ROLES),
                    csrf=tokens[user],ready=ready,pair=[labels[u,current] for u in USERS[:2]] if current and adjudicator else [],
                    message="Frozen" if frozen else "Waiting for both reviewers." if adjudicator and blind else "Review complete.")
    return app


if __name__=="__main__":
    from waitress import serve
    cases=prepare()
    path=ROOT/"users.json"
    if not path.exists():
        passwords={u:secrets.token_urlsafe(20) for u in USERS}
        freeze(ROOT,{"users.json":canonical({u:generate_password_hash(p) for u,p in passwords.items()}),
                     "local-access.json":canonical(passwords)})
    print("Local review on http://127.0.0.1:8752/ · 84 cases",flush=True)
    serve(create_app(ROOT,cases,json.loads(path.read_bytes())),host="127.0.0.1",port=8752,threads=2)
