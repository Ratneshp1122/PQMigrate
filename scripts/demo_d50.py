"""Build a portable offline walk-through from the pinned synthetic lab only."""
import json
from html import escape
from pathlib import Path

folder=Path("runtime/d50-lab")
prov=json.loads((folder/"provenance.json").read_text("utf8"))
report=json.loads((folder/"report.json").read_text("utf8"))
if prov["snapshot_sha256"]!="194a61a1a93cd22207fce98b7a54311b5e515448648ad12c10c56912b29b06f1": raise ValueError("Not the pinned synthetic lab")
cards=[]
for row in report["records"]:
    f=row["finding"]
    if f["detection_type"]!="linked_operation" or f["operation"]=="configure":
        continue
    loc=f["location"]
    def show(v):
        return escape(str(v).replace("_"," "))
    cards.append(f"""<details><summary>{show(f['primitive_name'])} &nbsp; / &nbsp; {show(f['operation'])}
    <strong>{show(f['role'])}</strong></summary>
    <p>{escape(loc['file_path'])} · line {int(loc['line_number'])} · {show(f['confidence'])}</p>
    <p>{escape(f['context_evidence'])}</p><p>Reviewer action · Check the caller and protocol constraints before approving any change.</p></details>""")
if len(cards)!=20 or report["errors"]:
    raise ValueError("Unexpected synthetic report")
page="""<!doctype html><html lang="en"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; form-action 'none'; base-uri 'none'">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>PQMigrate | Private demonstration</title>
<style>body{font:17px/1.55 system-ui;background:#f7f3e8;color:#123b35;max-width:910px;margin:6vh auto;padding:0 5vw}
h1{font:normal clamp(36px,6vw,68px)/1.06 Georgia;margin:.5em 0}
small{letter-spacing:.14em;font-weight:bold}details{border-top:1px solid #abc1b4;padding:18px 0}summary{cursor:pointer}strong{float:right;color:#87412b}summary:after{content:'';display:block;clear:both}details p{padding:0 1em;overflow-wrap:anywhere}p{max-width:66ch}header{padding-bottom:30px}</style>
<header><small>PQMIGRATE / PRIVATE DEMO / SYNTHETIC DATA</small><h1>From a call to a decision</h1>
<p>Open a row to inspect its source location and evidence. Compare a signing call with an unknown role. An unknown role means the scanner lacks enough context to recommend a change.</p>
<p>20 operation sites · six-language lab · offline review only</p></header>"""+"".join(cards)+"</html>"
target=Path("../PQMigrate-Business/Private-demo.html")
if any(t in page.lower() for t in ("<script","<form","http://","https://","@gmail","users\\","file://")):
    raise ValueError("External reference")
target.write_text(page,"utf8")
print("Private demo",len(cards))
