"""File-local JVM and JavaScript signatures. Cache only normalized observations."""
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from tree_sitter import Language, Parser
import tree_sitter_java
import tree_sitter_typescript
import tree_sitter_rust
from .rust_calls import rust_calls
import tree_sitter_javascript

from .patterns import Family, Pattern, Risk
from .python_scanner import Finding
from ..resolver.context_inference import InferenceResult
from ..schema.models import CryptoRole, CryptoOperation, ConfidenceLevel


def nodes(root):
    pending = [root]
    while pending:
        node = pending.pop()
        yield node
        pending.extend(reversed(node.named_children))


def text(node):
    return node.text.decode("utf8") if node else ""


def observation(node, algorithm, operation, role, api):
    return [node.start_point.row + 1, node.start_point.column, algorithm, operation, role, api]


def java_calls(root):
    from .java_flow import operations, key_uses
    setup = list(java_configurations(root))
    from .java_typed import typed_calls, dedicated_roles, BC
    yield from setup
    calls = list(operations(root, setup)) if setup else []
    key_uses(root, setup + calls)
    dedicated_roles(calls)
    from .java_consumers import refine
    refine(root, calls)
    yield from calls
    yield from typed_calls(root, calls)
    if b"org.bouncycastle.crypto." in root.text:
        yield from typed_calls(root, calls, BC)


def java_configurations(root):
    imports = {text(n).strip() for n in root.named_children if n.type == "import_declaration"}
    shadowed = {text(n.child_by_field_name("name")) for n in nodes(root) if n.type in
                {"class_declaration", "variable_declarator", "formal_parameter", "record_declaration"}}
    stars = {s[7:-3] for s in imports if s.endswith(".*;") and not s.startswith("import static")}
    def imported(api,simple):
        if f"import {api};" in imports:
            return True
        return (api.rpartition(".")[0] in stars and stars <= {"java.security","java.util","java.io","javax.crypto","java.security.spec"}
                and not any(x.endswith("."+simple+";") for x in imports))
    for node in nodes(root):
        if node.type != "method_invocation":
            continue
        receiver = text(node.child_by_field_name("object"))
        method = text(node.child_by_field_name("name"))
        args = node.child_by_field_name("arguments").named_children
        if method != "getInstance" or len(args) not in (1, 2):
            continue
        for api in ("java.security.Signature", "javax.crypto.Cipher", "javax.crypto.KeyAgreement",
                    "java.security.KeyPairGenerator", "java.security.MessageDigest", "javax.crypto.Mac"):
            simple = api.split(".")[-1]
            if receiver != api and not (receiver == simple and simple not in shadowed and imported(api,simple)):
                continue
            literal = re.fullmatch(r'"([A-Za-z0-9./_-]+)"', text(args[0]))
            if not literal:
                # A dynamic name proves configuration only. Keep the algorithm unresolved.
                role = {"Signature": "signature", "KeyAgreement": "key_establishment",
                        "MessageDigest": "hash", "Mac": "mac"}.get(simple, "unknown")
                yield observation(node, "JCA "+simple, "configure", role, api+".getInstance")
                continue
            name = literal[1].upper()
            if simple == "Signature" and re.fullmatch(r"SHA(?:1|224|256|384|512)WITH(?:RSA|ECDSA)|ED25519|ED448|RSASSA-PSS", name):
                role = "signature"
            elif simple == "KeyAgreement" and name in {"ECDH","DH","X25519","X448","XDH"}:
                role = "key_establishment"
            elif simple == "Cipher" and name.split("/")[0] in {"RSA","AES"}:
                role = "unknown"
            elif simple == "KeyPairGenerator" and name in {"RSA","EC","ED25519","ED448","X25519","X448","DH"}:
                role = "unknown"
            elif simple == "MessageDigest" and name in {"SHA-256","SHA-384","SHA-512","SHA-1","MD5"}:
                role = "hash"
            elif simple == "Mac" and name in {"HMACSHA256","HMACSHA384","HMACSHA512"}:
                role = "mac"
            else:
                continue
            yield observation(node, name, "configure", role, api+".getInstance")


def static_property(obj, key):
    if obj.type != "object":
        return None
    found = []
    for prop in obj.named_children:
        if prop.type != "pair" or prop.child_by_field_name("key").type == "computed_property_name":
            return None
        if text(prop.child_by_field_name("key")).strip("'\"") == key:
            found.append(prop.child_by_field_name("value"))
    return found[0] if len(found)==1 else None


def const_header(obj):
    """Only a literal local const, with no intervening references or escapes."""
    if obj.type!="object":
        return
    headers=[]
    for prop in obj.named_children:
        if prop.type=="shorthand_property_identifier":
            if text(prop)=="header":
                headers.append(prop)
        elif prop.type=="pair" and prop.child_by_field_name("key").type!="computed_property_name":
            if text(prop.child_by_field_name("key")).strip("'\"")=="header":
                headers.append(prop.child_by_field_name("value"))
        else:
            return
    if len(headers)!=1 or headers[0].type not in {"identifier","shorthand_property_identifier"}:
        return
    name=text(headers[0])
    stmt=obj
    while stmt.parent and stmt.parent.type not in {"statement_block","program"}:
        if stmt.type in {"arrow_function","function_expression","function_declaration"}:
            return
        stmt=stmt.parent
    if not stmt.parent or stmt.type not in {"lexical_declaration","expression_statement","return_statement"}:
        return
    import re
    word=re.compile(r"(?<![\w$])"+re.escape(name)+r"(?![\w$])")
    if len(word.findall(text(stmt)))!=(2 if headers[0].type=="identifier" and name=="header" else 1):
        return
    for prev in reversed(stmt.parent.named_children[:stmt.parent.named_children.index(stmt)]):
        if not word.search(text(prev)):
            continue
        if prev.type=="lexical_declaration" and text(prev.children[0])=="const" and len(prev.named_children)==1:
            decl=prev.named_children[0]
            if text(decl.child_by_field_name("name"))==name:
                val=decl.child_by_field_name("value")
                if val and val.type=="object" and all(p.type=="pair" and p.child_by_field_name("value").type=="string" for p in val.named_children):
                    return val
        return


def jws_role(args):
    value = args[1] if len(args)==3 else None
    if len(args)==1:
        header = const_header(args[0]) or static_property(args[0], "header")
        if header:
            value = static_property(header,"alg")
    if value and value.type=="string":
        alg = text(value)[1:-1]
        if re.fullmatch(r"(?:RS|PS|ES)(?:256|384|512)|EdDSA",alg):
            return "signature"
        if re.fullmatch(r"HS(?:256|384|512)",alg):
            return "mac"
    return "unknown"


def js_calls(root):
    imports, declarations, jws = {}, set(), set()
    providers = {}
    for n in root.named_children:
        external = re.fullmatch(
            r"""(?:import\s+(.+?)\s+from\s+['"](jose|jsonwebtoken)['"]|const\s+(.+?)\s*=\s*require\(['"](jose|jsonwebtoken)['"]\))\s*;?""",
            text(n), re.S)
        if external:
            spec, provider = external[1] or external[3], external[2] or external[4]
            if spec.startswith("{"):
                for part in spec.strip("{} ").split(","):
                    names = re.split(r"\s+as\s+|\s*:\s*",part.strip())
                    if names[0] and " " not in names[0]:
                        providers[names[-1]] = (provider,names[0])
            else:
                providers[spec.split()[-1]] = (provider,None)
            declarations.add(n.id)
            continue
        library = re.fullmatch(r"""const\s+(\w+)\s*=\s*require\(\s*['"]jws['"]\s*\)\s*;?""",text(n))
        if library:
            jws.add(library[1])
            declarations.add(n.id)
            continue
        match = re.fullmatch(
            r"""(?:import\s+(.+?)\s+from\s+['"](?:node:)?crypto['"]|"""
            r"""const\s+(.+?)\s*=\s*require\(\s*['"](?:node:)?crypto['"]\s*\))\s*;?""",
            text(n), re.S)
        if not match:
            continue
        spec = (match[1] or match[2]).strip()
        if re.fullmatch(r"(?:\*\s+as\s+)?\w+", spec):
            imports[spec.split()[-1]] = ""
        elif spec.startswith("{") and spec.endswith("}"):
            for item in spec[1:-1].split(","):
                binding = re.fullmatch(r"\s*(\w+)(?:(?:\s+as\s+|\s*:\s*)(\w+))?\s*", item)
                if binding:
                    imports[binding[2] or binding[1]] = binding[1]
        else:
            continue
        declarations.add(n.id)
    blocked = set()
    for top in root.named_children:
        if top.id in declarations:
            continue
        for n in nodes(top):
            if n.type not in {"identifier","shorthand_property_identifier_pattern"}:
                continue
            parent = n.parent
            if parent.type == "member_expression" and parent.child_by_field_name("object") == n:
                continue
            if parent.type == "call_expression" and parent.child_by_field_name("function") == n:
                continue
            blocked.add(text(n))
    # Only single-definition const bindings with no writes or reassignment.
    local, unsafe = {}, set()
    for n in nodes(root):
        if n.type=="variable_declarator":
            name = text(n.child_by_field_name("name"))
            value = n.child_by_field_name("value")
            if name in local or not text(n.parent).startswith("const ") or not value:
                unsafe.add(name)
            else:
                local[name] = (value,n.parent.parent)
        if n.type=="assignment_expression":
            unsafe.add(text(n.child_by_field_name("left")).split(".")[0])
        if n.type=="formal_parameters":
            unsafe.update(text(x) for x in nodes(n) if x.type=="identifier")
    def const(name,node):
        if name in unsafe or name not in local:
            return None
        value,scope=local[name]
        if value.end_byte<node.start_byte<scope.end_byte:
            return value

    for node in nodes(root):
        if node.type != "call_expression":
            continue
        fn = text(node.child_by_field_name("function"))
        args = node.child_by_field_name("arguments").named_children
        alias, _, suffix = fn.partition(".")
        binding = const(alias,node)
        if binding and text(binding) in {"window.crypto.subtle","globalThis.crypto.subtle","crypto.subtle"} and text(binding).split(".")[0] not in blocked:
            yield from web_call(node,suffix,args,fn)
            continue
        if binding and binding.type=="call_expression" and suffix=="digest" and len(args)<=1:
            source=text(binding.child_by_field_name("function"))
            base,_,member=source.partition(".")
            argv=binding.child_by_field_name("arguments").named_children
            if (base in imports and base not in blocked and "require" not in blocked
                    and (imports[base] or member)=="createHash" and argv and argv[0].type=="string"):
                algo=text(argv[0])[1:-1].upper()
                if re.fullmatch("SHA(?:1|224|256|384|512)|MD5",algo):
                    yield observation(node,algo,"hash","hash",fn+"; inferred from "+source)
                    continue
        if args and args[0].type=="identifier" and ".subtle." in fn:
            config=const(text(args[0]),node)
            if config and config.type=="object":
                args=[config,*args[1:]]
        if alias in blocked:
            continue
        if alias in providers and "require" not in blocked:
            provider, member = providers[alias]
            if member and suffix:
                continue
            op = {"jose":{"jwtVerify":"verify","compactVerify":"verify","flattenedVerify":"verify",
                          "jwtDecrypt":"decrypt","compactDecrypt":"decrypt","importJWK":"parse",
                          "generateKeyPair":"generate"},
                  "jsonwebtoken":{"verify":"verify","sign":"sign"}}[provider].get(member or suffix)
            if op and len(args) >= (1 if op in {"parse","generate"} else 2):
                yield observation(node, provider, op, "unknown", fn)
        elif alias in jws and "require" not in blocked:
            if (suffix, len(args)) in {("sign", 1), ("verify", 3), ("createSign", 1)}:
                # JWS also supports MACs. Avoid claiming asymmetric signing.
                role = jws_role(args)
                header = const_header(args[0]) if len(args)==1 and role!="unknown" else None
                if header:
                    fn += f"; inferred from constant JWS header at line {header.start_point.row+1}"
                yield observation(node, "JWS", "configure" if suffix=="createSign" else suffix, role, fn)
        elif alias in imports and "require" not in blocked:
            method = ".".join(filter(None, (imports[alias], suffix)))
            if method in {"createHash","createHmac"} and len(args) in ((1,2) if method=="createHash" else (2,3)):
                if args[0].type != "string":
                    continue
                algo = text(args[0])[1:-1].upper()
                if not re.fullmatch("SHA(?:1|224|256|384|512)|MD5",algo):
                    continue
                chain = node
                while chain.parent and chain.parent.type=="member_expression" and chain.parent.child_by_field_name("object")==chain:
                    member = text(chain.parent.child_by_field_name("property"))
                    outer = chain.parent.parent
                    if outer.type!="call_expression" or outer.child_by_field_name("function")!=chain.parent:
                        break
                    count = len(outer.child_by_field_name("arguments").named_children)
                    if member=="digest" and count <= 1:
                        yield observation(outer,algo if method=="createHash" else "HMAC-"+algo,"hash",
                                          "hash" if method=="createHash" else "mac",fn+" chained digest")
                    if member!="update" or count not in (1,2):
                        break
                    chain = outer
            elif method=="diffieHellman" and len(args)==1:
                yield observation(node,"Node crypto","exchange","key_establishment",fn)
            elif method=="hash" and len(args) in (2,3):
                yield observation(node,"Node crypto","hash","hash",fn)
            elif method in {"sign", "verify"} and len(args) in ({3,4} if method == "sign" else {4,5}):
                yield observation(node, "Node crypto", method, "signature", fn)
            elif method in {"createPrivateKey","createPublicKey","createSecretKey"} and len(args) in (1,2):
                yield observation(node, "Node crypto", "parse", "unknown", fn)
            elif method in {"generateKeyPair","generateKeyPairSync"} and len(args) == (3 if method == "generateKeyPair" else 2):
                key = re.fullmatch(r"""['"](rsa|rsa-pss|ec|ed25519|ed448|x25519|x448|dh)['"]""", text(args[0]))
                if key:
                    yield observation(node, key[1].upper(), "generate", "unknown", fn)
            elif method in {"publicEncrypt","privateDecrypt"} and len(args) == 2:
                # Data purpose (application payload vs key transport) is not established.
                op = "encrypt" if method == "publicEncrypt" else "decrypt"
                yield observation(node, "RSA", op, "unknown", fn)
            elif method in {"createSign", "createVerify"} and len(args) in (1,2):
                yield observation(node, "Node crypto", "configure", "signature", fn)
            elif method.startswith("webcrypto.subtle."):
                yield from web_call(node, method.removeprefix("webcrypto.subtle."), args, fn)
        elif alias not in imports and fn.startswith(("crypto.subtle.", "globalThis.crypto.subtle.", "window.crypto.subtle.")):
            yield from web_call(node, fn.split("subtle.", 1)[1], args, fn)


def web_call(node, op, args, fn):
    if not args:
        return
    value = args[0]
    if value.type == "object":
        pairs = value.named_children
        if any(p.type != "pair" or p.child_by_field_name("key").type == "computed_property_name" for p in pairs):
            return
        names = [p for p in pairs if text(p.child_by_field_name("key")).strip("'\"") == "name"]
        if len(names) != 1:
            return
        value = names[0].child_by_field_name("value")
    literal = re.fullmatch(r"""['"]([a-zA-Z0-9_-]+)['"]""", text(value))
    if not literal:
        return
    name = literal[1].upper()
    if op=="digest" and len(args)==2 and name in {"SHA-1","SHA-256","SHA-384","SHA-512"}:
        yield observation(node, name, "hash", "hash", fn)
    elif op in {"sign","verify"} and name=="HMAC" and len(args)==(3 if op=="sign" else 4):
        yield observation(node, name, op, "mac", fn)
    elif op in {"sign","verify"} and len(args) == (3 if op == "sign" else 4):
        if name in {"ED25519","RSASSA-PKCS1-V1_5","ECDSA","RSA-PSS"}:
            yield observation(node, name, op, "signature", fn)
    elif op in {"encrypt","decrypt"} and len(args) == 3 and name in {"RSA-OAEP","AES-GCM","AES-CBC"}:
        yield observation(node, name, op, "unknown" if name == "RSA-OAEP" else "encryption", fn)
    elif op in {"deriveBits","deriveKey"} and len(args) == (3 if op == "deriveBits" else 5):
        if name in {"ECDH","X25519"}:
            yield observation(node, name, "derive", "key_establishment", fn)


def parse_compatible(parser, data, suffix):
    """Keep source coordinates intact for two narrow grammar limitations."""
    root = parser.parse(data).root_node
    if root.has_error and suffix == ".js":
        # The grammar accepts @decorator(expr) but can reject @(expr).
        # Preserve the expression and byte positions by using one indentation byte.
        spans = list(re.finditer(rb"(?m)^[ \t]* @\(",data))
        if spans:
            patched = bytearray(data)
            notes = []
            for match in spans:
                patched[match.end()-3:match.end()] = b"@D("
                notes.append({"line":data.count(b"\n",0,match.start())+1,"reason":"parenthesized decorator"})
            retry = parser.parse(bytes(patched)).root_node
            starts = {n.start_byte for n in nodes(retry) if n.type=="decorator"}
            if not retry.has_error and all(m.end()-3 in starts for m in spans):
                return retry, notes
    if not root.has_error or suffix not in {".tsx",".rs"}:
        return root, []
    fixes = []
    masked = bytearray(data)
    for node in nodes(root):
        if not node.is_error and not node.is_missing:
            continue
        if node.is_missing or not node.parent:
            return root, []
        if (suffix == ".rs" and node.parent.type == "where_clause" and node.text == b"dyn"
            and node.next_named_sibling and node.next_named_sibling.type == "where_predicate"
            and re.match(rb"dyn\s+\w+\s*:", data[node.start_byte:node.start_byte+256])):
            note = "Rust dyn bound"
        elif (suffix == ".tsx" and node.parent.type == "jsx_element"
              and node.prev_named_sibling and node.prev_named_sibling.type == "jsx_text"
              and node.next_named_sibling and node.next_named_sibling.type == "jsx_closing_element"
              and re.fullmatch(rb"& [A-Za-z0-9 ,.?!()'-]+",node.text)):
            note = "JSX literal ampersand"
        else:
            return root, []
        width = 3 if suffix == ".rs" else 1
        masked[node.start_byte:node.start_byte+width] = b" "*width
        fixes.append({"line":node.start_point.row+1,"reason":note})
    retry = parser.parse(bytes(masked)).root_node
    return (retry, fixes) if not retry.has_error else (root, [])


def scan_platforms(tree, inventory, progress, engine, cache_path, errors, recoveries=None):
    findings = []
    hits = 0
    parsers = {".rs": Parser(Language(tree_sitter_rust.language())),
               ".ts": Parser(Language(tree_sitter_typescript.language_typescript())),
               ".tsx": Parser(Language(tree_sitter_typescript.language_tsx())),
               ".java": Parser(Language(tree_sitter_java.language())),
               ".js": Parser(Language(tree_sitter_javascript.language()))}
    from .java_links import link, summarize
    units = {}
    pending = {}
    def flush():
        if pending:
            with db:
                db.executemany("INSERT OR IGNORE INTO observations VALUES (?,?)", pending.items())
            pending.clear()

    with closing(sqlite3.connect(cache_path, timeout=10)) as db:
        db.execute("CREATE TABLE IF NOT EXISTS observations (key TEXT PRIMARY KEY, data TEXT)")
        for item in inventory:
            path = tree / item["path"]
            suffix = path.suffix
            if suffix in {".cjs", ".mjs"}:
                suffix = ".js"
            if suffix not in parsers:
                continue
            key = "links-v1" + engine + suffix + item["sha256"]
            cached = db.execute("SELECT data FROM observations WHERE key=?", (key,)).fetchone()
            if cached or key in pending:
                rows, unit = json.loads(cached[0] if cached else pending[key])
                hits += 1
            else:
                root, notes = parse_compatible(parsers[suffix],path.read_bytes(),suffix)
                if notes and recoveries is not None:
                    recoveries.extend(dict(note,path=item["path"]) for note in notes)
                if root.has_error:
                    errors.append(item["path"] + ": syntax error")
                    progress.update(str(path))
                    continue
                try:
                    rows = list(java_calls(root) if suffix == ".java" else rust_calls(root) if suffix == ".rs" else js_calls(root))
                except UnicodeDecodeError:
                    errors.append(item["path"] + ": invalid UTF-8")
                    progress.update(str(path))
                    continue
                unit = summarize(root,rows) if suffix==".java" else None
                if not notes:
                    pending[key] = json.dumps([rows,unit])
                if len(pending) >= 128:
                    flush()
            if unit:
                units[path] = unit
            for line, column, name, op, role, api in rows:
                family = Family.SYM if name.startswith("AES") else {"signature": Family.SIG, "hash": Family.HASH, "mac": Family.HASH}.get(role, Family.KEM)
                pattern = Pattern(name, family, Risk.MEDIUM if name in {"MD5","SHA-1"} else Risk.HIGH, False, "Review", "Check key and provider")
                inference = InferenceResult(role=CryptoRole(role), operation=CryptoOperation(op),
                    confidence=ConfidenceLevel.INFERRED if "; inferred from " in api else ConfidenceLevel.DIRECT, evidence=f"Line {line}: {api} ({name})",
                    evidence_line=line, evidence_col=column, call_text=api)
                findings.append(Finding(str(path), line, column, "linked_call", api, pattern, inference))
            progress.update(str(path), len(rows))
        flush()
    link(units, findings)
    from .java_evidence import refine_findings
    refine_findings(findings,parsers['.java'])
    return findings, hits
