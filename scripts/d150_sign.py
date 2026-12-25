"""Local integrity seal. Supply a separately trusted verification key in a real release."""
from pathlib import Path
import sys,base64
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from report.portfolio import manifest,seal,verify
folder=ROOT/'docs/research/study44'
files=[folder/n for n in ('D140_LAB.json','D150_REPLAY.csv','D150_PORTFOLIO.json','D150_ENGINEERING.json',
    'D150_CONTROLS.json','D150_SCHEDULE.json','D150_RELEASE.json','D150_DASHBOARD.html')]
pub=folder/'D150_PUBLIC.txt'
signature=folder/'D150_SIGNATURE.txt'
if sys.argv[1:]==['--lab-seal']:
    if pub.exists() or signature.exists():raise SystemExit('already sealed')
    key=Ed25519PrivateKey.generate()
    pub.write_bytes(base64.b64encode(key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)))
    signature.write_bytes(base64.b64encode(seal(files,key)))
verify(files,Ed25519PublicKey.from_public_bytes(base64.b64decode(pub.read_bytes())),base64.b64decode(signature.read_bytes()))
print('Detached local evidence signature verified')
