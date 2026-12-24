"""Offline certificate configuration evidence. No host connections or private key reads."""
import hashlib
from pathlib import Path
import re
import ssl


def certificate_id(pem):
    match = re.search(r"-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----",pem,re.S)
    if not match or "PRIVATE KEY" in pem:
        raise ValueError("Public certificate expected")
    der = ssl.PEM_cert_to_DER_cert(match[0])
    ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT).load_verify_locations(cadata=der)
    return "cert:sha256:"+hashlib.sha256(der).hexdigest()


def tls_edges(tree, files, errors):
    names = {i["path"] for i in files}
    for name in sorted(names):
        if not name.endswith((".conf",".cfg",".yaml",".yml")):
            continue
        raw=(tree/name).read_text("utf8",errors="replace")
        ingress="kind: Ingress" in raw and re.search(r"(?m)^\s*tls:\s*$",raw)
        for line in raw.splitlines():
            line=line.split("#")[0].strip()
            match=re.fullmatch(r"(?:SSLCertificateFile|bind\s+\S+\s+ssl\s+crt)\s+([\w./-]+\.crt)",line)
            if match:
                rel=(Path(name).parent/match[1]).as_posix()
                if rel in names:
                    try:
                        yield "file:"+name,"configured_certificate",certificate_id((tree/rel).read_text("ascii"))
                        continue
                    except (ValueError,ssl.SSLError):
                        errors.append(name+": invalid public certificate")
                yield "file:"+name,"unresolved_certificate","unknown"
            if ingress:
                secret=re.fullmatch(r"(?:-\s*)?secretName:\s*([\w.-]+)",line)
                if secret:
                    yield "file:"+name,"possible_tls_reference","secret-ref:"+secret[1]
    for name in sorted(names):
        if not name.endswith(".conf"):
            continue
        content = (tree/name).read_text("utf8",errors="replace")
        for raw in content.splitlines():
            line = raw.partition("#")[0].strip()
            protocols = re.fullmatch(r"ssl_protocols\s+([\w. ]+);", line)
            if protocols:
                for token in protocols[1].split():
                    yield "file:"+name, "configured_protocol", "protocol:"+token
            if not re.match(r"ssl_certificate\s",line):
                continue
            match = re.fullmatch(r"""ssl_certificate\s+["']?([a-zA-Z0-9_./-]+\.crt)["']?;""",line)
            if match:
                rel = (Path(name).parent/match[1]).as_posix()
                if rel in names:
                    try:
                        cert = certificate_id((tree/rel).read_text("ascii"))
                        yield "file:"+name, "configured_certificate", cert
                        yield "file:"+rel, "public_certificate", cert
                        continue
                    except (ValueError,ssl.SSLError):
                        errors.append(name+": invalid public certificate")
            yield "file:"+name,"unresolved_certificate","unknown"
