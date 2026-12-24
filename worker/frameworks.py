"""Unverified configuration leads. Never assign a protocol role by framework alone."""
import re
from pathlib import Path

FRAMEWORKS={
    ".java":("spring-security",r"\.oauth2ResourceServer\s*\("),
    ".py":("python-web",r"\b(?:JWTAuthentication|OAuth2PasswordBearer|HTTPBearer|SESSION_COOKIE_SECURE|ssl_context)\b"),
    ".go":("go-http",r"\b(?:ListenAndServeTLS|RunTLS|credentials\.NewTLS)\s*\("),
    ".cs":("aspnet",r"\.AddJwtBearer\s*\("),
    ".js":("node-http",r"\b(?:expressjwt|JwtModule\.register|https\.createServer)\s*\("),
}
FRAMEWORKS[".ts"]=FRAMEWORKS[".js"]


def framework_edges(tree,items):
    for item in items:
        path=item["path"]
        spec=FRAMEWORKS.get(Path(path).suffix)
        if not spec:
            continue
        for i,line in enumerate((tree/path).read_text("utf8",errors="replace").splitlines(),1):
            if not line.lstrip().startswith(("#","//","*","/*")) and re.search(spec[1],line):
                yield "file:"+path,"framework_candidate",f"framework:{spec[0]}:{i}"
