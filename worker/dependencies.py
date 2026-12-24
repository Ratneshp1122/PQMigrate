"""Offline dependency evidence. A declared or locked package need not be executed."""
import json
import re
import tomllib
from xml.etree import ElementTree as ET

MANIFESTS = {"Gemfile.lock","poetry.lock","composer.lock","yarn.lock","build.gradle","build.gradle.kts","package.json", "package-lock.json", "go.mod", "go.sum",
             "requirements.txt", "pyproject.toml", "pom.xml", "Pipfile.lock", "Cargo.toml", "Cargo.lock"}
LIBRARIES = {"ring", "rustls", "sha2", "ed25519-dalek", "jws", "jose", "jsonwebtoken", "node-forge", "crypto-js", "cryptography",
             "pyjwt", "pycryptodome", "golang.org/x/crypto", "org.bouncycastle:bcprov-jdk18on"}


def package_id(package, version):
    if not isinstance(package, str) or not re.fullmatch(r"[\w@./:-]{1,200}", package) or "://" in package:
        raise ValueError("invalid package")
    if not isinstance(version, str) or not re.fullmatch(r"[\w.^~<>=!+* ,|-]{0,100}", version):
        version = "unspecified"
    return "package:"+package+"@"+(version or "unspecified")


def npm_links(raw, manifest):
    packages = json.loads(raw)["packages"]
    ids = {}
    for key, meta in packages.items():
        if "node_modules/" in key and not meta.get("link"):
            name = key.rsplit("node_modules/", 1)[1]
            ids[key] = package_id(name, meta.get("version"))
    for key, meta in packages.items():
        if key and key not in ids:
            continue
        parent = ids[key] if key else manifest
        for section in ("dependencies", "optionalDependencies", "devDependencies"):
            for dep in meta.get(section, {}):
                if not re.fullmatch(r"(?:@[\w.-]+/)?[\w.-]+", dep):
                    continue
                prefix = key
                while True:
                    candidate = (prefix + "/" if prefix else "") + "node_modules/" + dep
                    if candidate in ids:
                        yield parent, "requires" if key else "direct_lock", ids[candidate]
                        break
                    if not prefix:
                        yield parent, "unresolved_dependency", package_id(dep, None)
                        break
                    prefix = prefix.rpartition("node_modules/")[0].rstrip("/")


def dependencies(path):
    raw = path.read_text(encoding="utf8")
    if path.suffix==".csproj":
        if "<!" in raw:
            raise ValueError("XML declarations unsupported")
        try:
            xml=ET.fromstring(raw)
        except ET.ParseError as exc:
            raise ValueError("Invalid XML") from exc
        for ref in xml.findall(".//{*}PackageReference"):
            if ref.get("Include"):
                yield "declared",ref.get("Include"),ref.get("Version")
        return
    if path.name=="poetry.lock":
        for pkg in tomllib.loads(raw).get("package",[]):
            yield "locked",pkg["name"],pkg.get("version")
        return
    if path.name=="composer.lock":
        for pkg in json.loads(raw).get("packages",[]):
            yield "locked",pkg["name"],pkg.get("version")
        return
    if path.name=="Gemfile.lock":
        for name,version in re.findall(r"^    ([\w.-]+) \(([\w.-]+)\)$",raw,re.M):
            yield "locked",name,version
        return
    if path.name=="yarn.lock":
        for part in re.split(r"\n(?=[^\s#])",raw):
            name=re.match(r'^"?((?:@[\w.-]+/)?[\w.-]+)@',part)
            version=re.search(r'^\s+version:?\s+"?([\w.-]+)',part,re.M)
            if name and version:
                yield "locked",name[1],version[1]
        return
    if path.name.startswith("build.gradle"):
        for pkg,version in re.findall(r"""(?m)^\s*(?:api|implementation|runtimeOnly)\s*\(?\s*['"]([\w.-]+:[\w.-]+):([\w.+-]+)['"]""",raw):
            yield "declared",pkg,version
        return
    if path.name == "Cargo.toml":
        data = tomllib.loads(raw)
        for group in ("dependencies","dev-dependencies","build-dependencies"):
            for name, spec in data.get(group, {}).items():
                if isinstance(spec, dict):
                    yield group, spec.get("package",name), spec.get("version")
                else:
                    yield group, name, spec
    elif path.name == "Cargo.lock":
        for package in tomllib.loads(raw).get("package", []):
            yield "locked",package["name"],package.get("version")
    elif path.name == "pom.xml":
        if "<!DOCTYPE" in raw or "<!ENTITY" in raw:
            raise ValueError("XML declarations not supported")
        try:
            root = ET.fromstring(raw)
        except ET.ParseError as e:
            raise ValueError("invalid POM") from e
        for dep in root.findall("./{*}dependencies/{*}dependency"):
            group, artifact, version = [dep.findtext("{*}"+k) for k in ("groupId","artifactId","version")]
            if group and artifact:
                yield "declared", group+":"+artifact, version
    elif path.name == "Pipfile.lock":
        data = json.loads(raw)
        for section in ("default", "develop"):
            for package, spec in data.get(section, {}).items():
                yield "locked", package, spec.get("version")
    elif path.name in {"requirements.txt", "pyproject.toml"}:
        lines = (tomllib.loads(raw).get("project", {}).get("dependencies", [])
                 if path.name == "pyproject.toml" else raw.splitlines())
        for line in lines:
            match = re.fullmatch(r"\s*([\w.-]+)(?:\[[\w, .-]+\])?\s*([<>=!~\d.,*a-zA-Z+ -]*)\s*(?:#.*)?", line.split(";")[0])
            if match:
                yield "conditional" if ";" in line else "declared", match[1], match[2].strip()
    elif path.name == "package.json":
        data = json.loads(raw)
        for section in ("dependencies", "devDependencies", "optionalDependencies"):
            for name, version in data.get(section, {}).items():
                yield section, name, version
    elif path.name == "package-lock.json":
        for key, package in json.loads(raw)["packages"].items():
            if "node_modules/" in key and not package.get("link"):
                yield "locked", key.rsplit("node_modules/", 1)[1], package.get("version")
    else:
        block = False
        for line in raw.splitlines():
            indirect = "// indirect" in line
            line = line.split("//")[0].strip()
            if line == "require (":
                block = True
            elif line == ")":
                block = False
            elif path.name == "go.sum" or block or line.startswith("require "):
                parts = line.removeprefix("require ").split()
                if len(parts) >= 2:
                    yield ("checksum" if path.name == "go.sum" else "indirect" if indirect else "declared",
                           parts[0], parts[1].removesuffix("/go.mod"))
