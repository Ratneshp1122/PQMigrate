"""Targeted, unblinded D70r evidence audit. No scanner imports or target execution."""
import csv
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re

STUDY=Path("docs/research/study44")
ROLE="certificate_identity"


@lru_cache(None)
def manifest(group,repo):
    base=Path("runtime/d70r-"+group)/repo
    prov=json.loads((base/"provenance.json").read_text("utf8"))
    return {r["path"]:r["sha256"] for r in prov["source_files"]}


@lru_cache(None)
def source(group,repo,path):
    root=Path("runtime/d41-"+("input" if group=="after" else "batch"))/repo
    root=root/("repository" if group=="after" else "source")
    if not (root/path).resolve().is_relative_to(root.resolve()):
        raise ValueError("Path outside pin")
    data=(root/path).read_bytes()
    digest=sha256(data).hexdigest()
    if manifest(group,repo)[path]!=digest:
        raise ValueError("Source drift: "+path)
    return data.decode("utf8").splitlines(),digest


def compact(s):
    return re.sub(r"\s+","",s)


def java(row,lines,start,end):
    pair=re.search(r"\bKeyPair\s+(\w+)\s*=\s*\w+\.generateKeyPair\(\)",lines[start])
    if not pair or end<=start:
        return
    key=pair.group(1)
    if re.search(r"\b"+key+r"\s*=(?!=)","\n".join(lines[start+1:end])):
        return
    use=compact("".join(lines[end:end+1]))
    stmt=compact("".join(lines[start+1:end+1])).rsplit(";",2)
    stmt=stmt[-2] if len(stmt)>=2 and not stmt[-1] else stmt[-1]
    stmt+=compact("".join(lines[end+1:end+10])).split(";")[0] if ";" not in use else ""
    pub,priv=key+".getPublic()",key+".getPrivate()"
    prefix="\n".join(lines[:end])
    def typed(method,kind):
        m=re.search(r"(\w+)\."+method+r"\(",use)
        return bool(m and re.search(r"\b"+kind+r"\s+"+m[1]+r"\b",prefix))
    if "newJcaContentSignerBuilder(" in stmt.replace("org.bouncycastle.operator.jcajce.","") and ".build("+priv+")" in use:
        return "signature","content signer consumes private key"
    if ".initSign("+priv in use and typed("initSign","Signature"):
        return "signature","typed Signature.initSign consumes private key"
    if "newJcaPGPKeyPair(PGPPublicKey.RSA_SIGN,"+key+"," in use:
        return "signature","explicit OpenPGP signature tag"
    if ".newEncapsulator("+pub in use and ("KEM.getInstance(" in use or typed("newEncapsulator","KEM")):
        return "key_establishment","KEM encapsulator receives public key"
    if "newKEMGenerateSpec.Builder("+pub in use:
        return "key_establishment","KEM generation builder"
    if "newDHUParameterSpec(" in use and ("DHUParameterSpec("+key+"," in use or ","+pub+"," in use):
        return "key_establishment","unified DH parameter"
    if ".init("+priv in use and typed("init","KeyAgreement"):
        return "key_establishment","typed KeyAgreement initialization"
    if typed("init","Cipher") and any(".init(Cipher."+mode+","+arg in use for mode,arg in
                                      [("WRAP_MODE",pub),("UNWRAP_MODE",priv)]):
        return "key_transport","typed Cipher wrap or unwrap mode"
    if "newJcaX509v3CertificateBuilder(" in stmt and pub in use:
        return ROLE,"certificate subject public key"
    # Check actual helper bodies in the pinned source, including forwarded overloads.
    if "makeV1Certificate("+key+"," in use:
        code=compact(prefix+"\n"+"\n".join(lines[end:]))
        if ("makeV1Certificate(KeyPairsubKP," in code and "subPub=subKP.getPublic()" in code
                and re.search(r"newJcaX509v1CertificateBuilder\([^;]+,subPub\);",code)):
            return ROLE,"subject key reaches X.509 v1 builder"
    for cls in ("TestUtils","TestCertificateGen"):
        if cls+"." not in use:
            continue
        path="prov/src/test/java/org/bouncycastle/jce/provider/test/"+cls+".java"
        body,digest=source(row["group"],row["repository"],path)
        code=compact("\n".join(body))
        if cls+".createSelfSignedCert(" in stmt and stmt.endswith(","+key+")"):
            if ("returncreateSelfSignedCert(newX500Name(dn),sigName,keyPair)" in code
                and "setSubjectPublicKeyInfo(SubjectPublicKeyInfo.getInstance(keyPair.getPublic().getEncoded()))" in code):
                return ROLE,"forwarded self-signed certificate subject",path,digest
        if cls+".createCert(" in stmt and stmt.endswith(","+pub+")"):
            if ("returncreateCert(signerName,signerKey,newX500Name(dn),sigName,extensions,pubKey)" in code
                and "setSubjectPublicKeyInfo(SubjectPublicKeyInfo.getInstance(pubKey.getEncoded()))" in code):
                return ROLE,"forwarded certificate subject public key",path,digest


def check(row, omit_consumer=False):
    lines,digest=source(row["group"],row["repository"],row["path"])
    start=int(row["line"])-1
    end=int(re.search(r"at line (\d+)",row["evidence"].split("; inferred from ")[-1])[1])-1
    if omit_consumer:
        lines=lines.copy()
        lines[end]=''
    site=lines[start]
    use=lines[end]
    result=None
    if row["path"].endswith(".java"):
        result=java(row,lines,start,end)
    elif row["path"].endswith(".js"):
        match=re.search(r"const\s+header\s*=\s*\{\s*alg:\s*['\"](\w+)['\"]\s*\}",use)
        if (match and end<start and "jws.sign(" in site and
                re.search(r"\{\s*header(?:\s*:\s*header)?\s*,","\n".join(lines[start:start+3]))
                and not re.search(r"\bheader\b","\n".join(lines[end+1:start]))):
            result={"HS256":("mac","HS256 header"),"RS256":("signature","RS256 header")}.get(match[1])
    elif row["path"].endswith(".go"):
        parsed=re.search(r"(\w+),\s*\w+\s*:=\s*x509\.ParseCertificate\(",site)
        if parsed and end>start:
            key=parsed[1]
            append=re.search(r"(\w+)\s*=\s*append\(\1,\s*"+key+r"\)",use)
            if append and re.search(r"\b"+append[1]+r"\s*(?::=\s*)?\[\]\*x509\.Certificate",
                                    "\n".join(lines[max(0,start-60):start])):
                result=ROLE,"typed certificate chain"
            elif key+".Raw" in use and 'Type: "CERTIFICATE"' in use and "pem.Block" in use:
                result=ROLE,"PEM certificate serialization"
            elif key+".SignatureAlgorithm" in use:
                result=ROLE,"metadata only"
    role,reason,*extra=result or ("unknown","manual review needed")
    status="evidence_supported" if role==row["role"] else "unconfirmed"
    if reason=="metadata only":
        status="rubric_review"
    return dict(repository=row["repository"],path=row["path"],line=start+1,column=row["column"],
                source_sha256=digest,consumer_line=end+1,reported=row["role"],observed=role,
                basis=reason,status=status,helper_path=extra[0] if extra else "",
                helper_sha256=extra[1] if extra else "",human_review="pending")


if __name__=="__main__":
    from collections import Counter
    with (STUDY/"D70r_REVIEW.csv").open(encoding="utf8") as stream:
        rows=list(csv.DictReader(stream))
    if len(rows)!=102 or len({(x["repository"],x["path"],x["line"],x["column"]) for x in rows})!=102:
        raise ValueError("Review scope changed")
    results=[]
    for row in rows:
        result=check(row)
        result["with_consumer_removed"]=check(row,omit_consumer=True)["observed"]
        if result["with_consumer_removed"]!="unknown":
            raise ValueError(("Control failed",row["path"],row["line"]))
        results.append(result)
    with (STUDY/"D70s_EVIDENCE_102.csv").open("w",encoding="utf8",newline="") as stream:
        w=csv.DictWriter(stream,fieldnames=results[0],lineterminator="\n")
        w.writeheader()
        w.writerows(results)
    print(Counter(x["status"] for x in results))
    print(Counter(Path(x["path"]).name for x in results if x["status"]=="unconfirmed"))
