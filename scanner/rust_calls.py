"""Exact imported or qualified Rust constructors and functions, without macro expansion."""
import re


def rust_calls(root):
    aliases, blocked = {}, set()
    stack = [root]
    calls = []
    while stack:
        n = stack.pop()
        if n.type in {"macro_invocation","macro_definition"}:
            continue
        if n.type == "use_declaration" and n.parent == root:
            decl = n.text.decode("utf8").removeprefix("pub ").removeprefix("use ").rstrip(";")
            group = re.fullmatch(r"([\w:]+)::\{([^{}]+)\}",decl)
            names = [group[1]+"::"+part.strip() for part in group[2].split(",")] if group else [decl]
            for name in names:
                path, _, alias = name.partition(" as ")
                alias = alias or path.split("::")[-1]
                if alias in aliases:
                    blocked.add(alias)
                aliases[alias] = path
        elif n.type in {"function_item","mod_item","struct_item","type_item","let_declaration","parameter"}:
            binding = n.child_by_field_name("name") or n.child_by_field_name("pattern")
            if binding:
                blocked.add(binding.text.decode("utf8"))
        elif n.type == "call_expression":
            calls.append(n)
        stack.extend(reversed(n.named_children))
    for call in calls:
        name = call.child_by_field_name("function").text.decode("utf8")
        if "." in name:
            var,_,method = name.partition(".")
            scope=call.parent
            while scope and scope.type!="function_item":
                scope=scope.parent
            if not scope or method not in {"sign","verify","finalize"}:
                continue
            pending=[scope]
            bindings=[]
            while pending:
                part=pending.pop()
                if part.type in {"let_declaration","parameter","assignment_expression"}:
                    ident=part.child_by_field_name("pattern") or part.child_by_field_name("left")
                    if ident and ident.text.decode()==var:
                        bindings.append(part)
                pending.extend(part.named_children)
            if len(bindings)!=1 or bindings[0].end_byte>call.start_byte:
                continue
            b=bindings[0]
            kind=b.child_by_field_name("type")
            value=b.child_by_field_name("value")
            if b.type=="parameter" and kind:
                path=kind.text.decode().lstrip("&")
            elif value and value.type=="call_expression" and b.parent.end_byte>call.end_byte:
                ctor=value.child_by_field_name("function").text.decode()
                if not ctor.endswith("::new"):
                    continue
                path=ctor[:-5]
            else:
                continue
            base,sep,rest=path.partition("::")
            if base in blocked:
                continue
            path=aliases.get(base,base)+sep+rest
            argc=len(call.child_by_field_name("arguments").named_children)
            if path in {"ring::signature::UnparsedPublicKey","aws_lc_rs::signature::UnparsedPublicKey"} and (method,argc)==("verify",2):
                role="signature"
            elif path in {"ring::signature::Ed25519KeyPair","aws_lc_rs::signature::Ed25519KeyPair"} and (method,argc)==("sign",1):
                role="signature"
            elif path in {"sha2::Sha256","sha2::Sha384","sha2::Sha512"} and (method,argc)==("finalize",0):
                role="hash"
                method="hash"
            else:
                continue
            yield [call.start_point.row+1,call.start_point.column,path,method,role,name+"; inferred from "+path]
            continue
        prefix, sep, rest = name.partition("::")
        if prefix in blocked:
            continue
        path = aliases.get(prefix,prefix)+sep+rest
        args = call.child_by_field_name("arguments").named_children
        if path in {"ring::hmac::sign","aws_lc_rs::hmac::sign"} and len(args)==2:
            result = ("Rust HMAC","sign","mac")
        elif path in {"ring::hmac::verify","aws_lc_rs::hmac::verify"} and len(args)==3:
            result = ("Rust HMAC","verify","mac")
        elif path in {"sha2::Sha224::digest","sha2::Sha384::digest","sha3::Sha3_256::digest",
                     "sha3::Sha3_512::digest","sha1::Sha1::digest"} and len(args)==1:
            result = (path.split("::")[1],"hash","hash")
        elif path in {"ring::digest::digest","aws_lc_rs::digest::digest"} and len(args)==2:
            result = ("Rust digest","hash","hash")
        elif path in {"sha2::Sha256::digest","sha2::Sha512::digest"} and len(args)==1:
            result = (path.split("::")[1],"hash","hash")
        elif path in {"ring::agreement::agree_ephemeral","aws_lc_rs::agreement::agree_ephemeral"}:
            result = ("Rust agreement","exchange","key_establishment")
        elif path in {"ed25519_dalek::SigningKey::generate","ed25519_dalek::SigningKey::from_bytes"}:
            result = ("ED25519","generate" if path.endswith("generate") else "parse","signature")
        elif path in {"ring::signature::UnparsedPublicKey::new","aws_lc_rs::signature::UnparsedPublicKey::new"}:
            result = ("Rust signature","configure","signature")
            parent = call.parent
            if (len(args)==2 and parent.type=="field_expression"
                    and parent.child_by_field_name("field").text==b"verify"
                    and parent.parent.type=="call_expression"
                    and len(parent.parent.child_by_field_name("arguments").named_children)==2):
                field = parent.child_by_field_name("field")
                yield [field.start_point.row+1,field.start_point.column,"Rust signature","verify","signature",path+".verify"]
        elif path == "rsa::RsaPrivateKey::new" and len(args)==2:
            result = ("RSA","generate","unknown")
        else:
            continue
        yield [call.start_point.row+1,call.start_point.column,*result,path]
