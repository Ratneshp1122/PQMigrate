"""Static-analysis demonstration only: this target code is never executed."""
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import hashes

def signed_message(message):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return key.sign(message, padding.PKCS1v15(), hashes.SHA256())
