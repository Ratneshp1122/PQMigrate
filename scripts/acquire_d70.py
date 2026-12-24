"""Download public development samples only. Preserve prior held-out cohorts."""
import csv, sys, json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from worker.acquisition import acquire_repository
projects = """pallets/itsdangerous pyca/bcrypt pyca/pynacl certifi/python-certifi lepture/authlib
jpadilla/pyjwkest pyotp/pyotp pyca/pyopenssl theskumar/python-dotenv urllib3/urllib3
go-jose/go-jose square/go-jose filippoio/age google/uuid golang/oauth2
gorilla/securecookie gorilla/sessions google/go-tpm go-chi/chi
auth0/node-jwks-rsa auth0/node-jws auth0/node-jwa uuidjs/uuid
brix/crypto-js paulmillr/noble-hashes paulmillr/noble-curves bitwiseshiftleft/sjcl
rustls/rustls-pemfile rustls/webpki rustls/rustls-native-certs dalek-cryptography/curve25519-dalek
jwt/ruby-jwt ruby/openssl phpseclib/phpseclib firebase/php-jwt lcobucci/jwt
Cyan4973/xxHash jedisct1/libsodium libsodium-net/libsodium-net
apple/swift-crypto krzyzanowskim/CryptoSwift dart-lang/crypto google/tink
auth0/java-jwt jwt-dotnet/jwt davidanson/CertCheck google/gson
bcrypt-ruby/bcrypt-ruby dchest/tweetnacl-js open-source-parsers/jsoncpp""".split()
excluded={i["repository"].lower() for i in csv.DictReader(open("experiments/study44/versions/v2/repositories.csv"))}
def fetch(name):
    if name.lower() in excluded:
        return
    base=Path("runtime/d70-input")/name.replace("/","__")
    if base.exists():
        return
    base.mkdir(parents=True)
    try:
        _,meta=acquire_repository(name,None,base,lambda:None,timeout=160,max_bytes=65000000)
        (base/"meta.json").write_text(json.dumps(meta))
        print(name,"pinned",flush=True)
    except Exception as exc:
        print(name,str(exc),flush=True)
if __name__=="__main__":
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(fetch,projects))
