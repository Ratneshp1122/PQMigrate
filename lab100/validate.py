"""Run inside WSL. Only the packaged fixture is executable."""
import platform, tempfile, time, resource, json, sys, subprocess, hmac, ssl, shutil
from pathlib import Path
from statistics import median
from importlib.metadata import version
from pqcrypto.sign import ml_dsa_65 as dsa
from pqcrypto.kem import ml_kem_768 as kem
from pyasn1.codec.der.decoder import decode
from pyasn1_modules.rfc5280 import SubjectPublicKeyInfo
from .policy import plan,preview,gate,CHECKS

HERE=Path(__file__).parent
def check(ok):
    if not ok:raise RuntimeError("Validation failed")

def invoke(folder,*args):
    return subprocess.run(args,cwd=folder,capture_output=True,timeout=30,check=True).stdout

def tls(tmp):
    invoke(tmp,"openssl","req","-new","-x509","-newkey","rsa:2048","-nodes","-days","1",
           "-subj","/CN=localhost","-addext","subjectAltName=DNS:localhost","-keyout","key","-out","cert")
    def handshake(server_version,client_version):
        server=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        server.load_cert_chain(tmp/"cert",tmp/"key")
        client=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        client.load_verify_locations(tmp/"cert")
        server.minimum_version=server.maximum_version=server_version
        client.minimum_version=client.maximum_version=client_version
        a,b=ssl.MemoryBIO(),ssl.MemoryBIO()
        s=server.wrap_bio(a,b,server_side=True)
        c=client.wrap_bio(b,a,server_hostname="localhost")
        for _ in range(20):
            for side in [c,s]:
                try:side.do_handshake()
                except ssl.SSLWantReadError:continue
            if s.version() and s.version()==c.version() and c.getpeercert():
                return s.version()
        raise RuntimeError("Handshake incomplete")
    old,new=ssl.TLSVersion.TLSv1_2,ssl.TLSVersion.TLSv1_3
    original=handshake(old,old)
    try:handshake(new,old)
    except ssl.SSLError as e:
        check(e.reason in ("UNSUPPORTED_PROTOCOL","TLSV1_ALERT_PROTOCOL_VERSION"))
        failure=e.reason
    else:raise RuntimeError("Expected incompatible client")
    restored=handshake(old,old)
    check(original==restored=="TLSv1.2")
    return dict(configured="TLSv1.3 only",observed=handshake(new,new),legacy_error=failure,
                before=original,restored=restored,pqc_group="unmeasured")

def verify(pub,msg,sig):
    from pqcrypto import InvalidSignatureError
    try:
        dsa.verify(pub,msg,sig)
        return True
    except InvalidSignatureError:
        return False

def interop(tmp):
    def openssl(*args):return invoke(tmp,"openssl",*args)
    def public(alg):
        openssl("genpkey","-algorithm",alg,"-out","private")
        raw=openssl("pkey","-in","private","-pubout","-outform","DER")
        obj,rest=decode(raw,asn1Spec=SubjectPublicKeyInfo())
        check(not rest)
        return obj["subjectPublicKey"].asOctets()
    msg=b"test envelope"
    (tmp/"msg").write_bytes(msg)
    pk=public("ML-DSA-65")
    sig=openssl("pkeyutl","-sign","-rawin","-inkey","private","-in","msg")
    check(verify(pk,msg,sig) and not verify(pk,msg+b"!",sig) and not verify(dsa.keygen()[0],msg,sig))
    pk=public("ML-KEM-768")
    ct,ss=kem.encaps(pk)
    def decap(cipher):
        (tmp/"ct").write_bytes(cipher)
        return openssl("pkeyutl","-decap","-inkey","private","-in","ct")
    check(hmac.compare_digest(ss,decap(ct)))
    check(not hmac.compare_digest(ss,decap(ct[:-1]+bytes([ct[-1]^1]))))
    try:decap(ct[:-1])
    except subprocess.CalledProcessError:pass
    else:raise RuntimeError("Accepted invalid length")
    return dict(signature="OpenSSL sign to pqcrypto verify",kem="pqcrypto encapsulate to OpenSSL decapsulate",
                signature_bytes=len(sig),ciphertext_bytes=len(ct),shared_bytes=len(ss),kem_public=len(pk),dsa_public=dsa.PUBLIC_KEY_SIZE)

def measure():
    pub,key=dsa.keygen()
    kp,ks=kem.keygen()
    sig=dsa.sign(key,b"probe")
    ct,ss=kem.encaps(kp)
    check(kem.decaps(ks,ct)==ss)
    results={}
    for name,f in dict(signature_keygen=dsa.keygen,sign=lambda:dsa.sign(key,b"probe"),
                       verify=lambda:verify(pub,b"probe",sig),kem_keygen=kem.keygen,
                       encapsulate=lambda:kem.encaps(kp),decapsulate=lambda:kem.decaps(ks,ct)).items():
        samples=[]
        cpu=time.process_time_ns()
        for _ in range(20):
            t=time.perf_counter_ns()
            f()
            samples.append((time.perf_counter_ns()-t)/1000)
        results[name]=dict(median_us=median(samples),cpu_us=(time.process_time_ns()-cpu)/20000)
    return dict(samples=20,operations=results,peak_process_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                cpu=next((s.split(":")[-1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines() if s.startswith("model name")),platform.machine()),
                openssl=invoke(HERE,"openssl","version").decode().strip(),python=platform.python_version(),
                packages={n:version(n) for n in ["pqcrypto","pyasn1","pyasn1-modules","cryptography"]})

def main():
    dest=Path("docs/research/study44")
    src=(HERE/"fixture.py").read_text()
    check(Path("runtime/d90/src/fixture.py").read_text()==src)
    out=Path("runtime/d90/out")
    scan=json.loads((out/"report.json").read_bytes())
    cbom=json.loads((out/"report.cbom.json").read_bytes())
    records=[x["finding"] for x in scan["records"]]
    hits=[x for x in records if x["operation"]=="sign" and "RSA" in x["primitive_name"] and x["role"]=="signature"]
    check(bool(hits) and bool(cbom["components"]) and not scan["errors"])
    # Fixture has no protocol, certificate, HSM, persistent storage or remote peer.
    # Local key pairs and raw messages stay in process. Validate the provider below.
    decision=plan("RSA","signature",{k:True for k in CHECKS})
    req=(HERE/"rsa.txt").read_text()
    with tempfile.TemporaryDirectory() as directory:
        tmp=Path(directory)
        file=tmp/"fixture.py"
        deps=tmp/"requirements.txt"
        def run(expected):
            invoke(tmp,sys.executable,"-I","-m","py_compile",file.name)
            check(invoke(tmp,sys.executable,"-I",file.name).strip()==expected)
        file.write_text(src)
        deps.write_text(req)
        run(b"RSA")
        code,packages,diff=preview(src,req,decision)
        for row in packages.splitlines():
            package,required=row.split("==")
            check(version(package)==required)
        file.write_text(code)
        deps.write_text(packages)
        run(b"ML-DSA-65")
        interchange=interop(tmp)
        performance=measure()
        file.write_text(src)
        deps.write_text(req)
        check(file.read_text()==src and deps.read_text()==req)
        run(b"RSA")
        negotiated=tls(tmp)
    facts=dict(confirmed=bool(hits),playbook=decision["preview"],compatible=not decision["blockers"],
               original=True,compile=True,transformed=True,interop=True,performance=all(0<v["median_us"]<100000 for v in performance["operations"].values()),
               rollback=True,human_approval=False)
    report=dict(scope="Detached signature adapter only. KEM is a separate functional test. No production changes.",
                finding=hits[0]["id"],role=hits[0]["role"],risk=hits[0]["status"],cbom_components=len(cbom["components"]),
                plan=decision,interop=interchange,benchmark=performance,tls=negotiated,
                patch="Switch provider selector and add pinned dependency. Restore both original files to roll back.",
                checks=facts,gate=gate(facts))
    (dest/"D90_FIXTURE.diff").write_text(diff)
    (dest/"D90_LAB.json").write_text(json.dumps(report,indent=2)+"\n")
    print(report["gate"],negotiated,interchange)

if __name__=="__main__":main()
