"""Create two differently ordered, prediction-free D42 review packets."""
from replay_d100r import ROOT,BASE,sites,read,save
from pathlib import Path
import hashlib,random,zipfile,csv,json

guide="""# Original-cohort audit | Independent instructions

This is a retrospective audit of an exposed developer cohort. Do not use it to estimate repository-wide recall. No need to run any third-party code.

1. Review alone. Never consult the tool dashboard, the other packet, benchmark labels or an AI assistant. If you saw prior decisions or use outside assistance, disclose it in the return note.
2. Open source_url at the exact pinned commit. Inspect the named file and marked line, then its enclosing function, imports, types, callers and consumers. Column is zero-based in source bytes. Lines are one-based. If GitHub is unavailable, use an authorised local copy at the same revision. Mark an inaccessible source as unavailable.
3. For each marked site set presence to yes, no, uncertain or unavailable. Record the actual operation or unknown. Operations include sign, verify, generate, encrypt, decrypt, exchange, hash and parse. A method name by itself is insufficient evidence.
4. Record the principal evidenced role using signature, key_establishment, key_transport, encryption, authentication, hash, mac, certificate_identity, unknown or multiple. Cite additional roles in other_roles. A key type or successful parse alone does not establish a use. Distinguish a certificate subject from its issuer. Record an expected failure or misuse in notes. Do not assume a successful runtime call.
5. Give evidence as file and line references, then briefly explain the decision in reason. Include downstream uses or conflicts. No key material, tokens or pasted code. If no defensible role is available, use unknown.
6. Keep all 623 rows and IDs. Return answers.csv privately plus your name or reviewer ID, date, prior exposure and assistance declaration. Do not forward to the other reviewer.
7. A third person compares sealed returns only after both submissions. Compute raw agreement and Cohen's kappa before adjudication, preserve disagreements and record the rationale for every final label.
"""
def run():
    cases=[]
    for r in csv.DictReader((ROOT/"D100R_REPLAY.csv").open()):
        if r["group"]!="batch":continue
        name=r["repository"]
        prov=read(BASE/"batch"/name/"provenance.json")
        pin,=[x for x in csv.DictReader((ROOT/"D70s_REPLAY.csv").open()) if x["group"]=="batch" and x["repository"]==name]
        if pin["snapshot"]!=prov["snapshot_sha256"]:raise ValueError("Snapshot mismatch")
        sha=prov.get("source_commit") or pin["commit"]
        if not sha:raise ValueError(name)
        files={a["path"]:a["sha256"] for a in prov["source_files"]}
        for path,line,col,_,_ in sites(read(Path("runtime/d42-batch")/name/"report.json")):
            ident=hashlib.sha256(json.dumps([name,sha,path,line,col]).encode()).hexdigest()[:20]
            cases.append(dict(case_id=ident,source_url=f"https://github.com/{name.replace('__','/')}/blob/{sha}/{path}#L{line}",
                file_sha256=files[path],line=line,column=col,presence="",operation="",role="",other_roles="",evidence="",reason="",notes=""))
    if len(set(x["case_id"] for x in cases))!=623:raise ValueError("Cohort collision")
    for who in ("A","B"):
        ordered=cases.copy()
        random.Random("D100R"+who).shuffle(ordered)
        dest=BASE/("review-"+who)
        dest.mkdir(exist_ok=True)
        save(dest/"blank.csv",ordered)
        with zipfile.ZipFile(BASE/f"Reviewer-{who}-623.zip","w",zipfile.ZIP_DEFLATED) as z:
            z.write(dest/"blank.csv","answers.csv")
            z.writestr("README.md",guide)
        print(who,len(ordered))

if __name__=="__main__":run()
