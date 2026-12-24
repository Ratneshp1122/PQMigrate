"""Keep original failures. Add corrected public canonical paths as separate attempts."""
from public_d100r import *
if __name__=="__main__":
    canonical=["python-attrs/attrs","jaredhanson/passport","snapview/tokio-tungstenite"]
    prior={r["repository"].lower() for r in csv.DictReader(open("experiments/study44/versions/v2/repositories.csv"))}
    file=study/"D100R_PUBLIC.csv"
    rows=list(csv.DictReader(file.open()))
    for repo in canonical:
        if repo.lower() in prior or any(x["repository"]==repo for x in rows):continue
        if "--fetch" in sys.argv:
            source(repo)
        else:
            work=base/"public"/repo.replace("/","__")
            item=(repo,work,read(work/"meta.json")["source_commit"]) if (work/"meta.json").exists() else (repo,None,"")
            rows.append(scan(item))
    if "--fetch" not in sys.argv:save(file,rows)
