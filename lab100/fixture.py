"""Isolated, detached signature contract with a prebuilt provider adapter."""
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import hashes
from cryptography.exceptions import InvalidSignature
PROVIDER = "RSA"

def pair():
    if PROVIDER=="RSA":
        key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        return key.public_key(),key
    from pqcrypto.sign import ml_dsa_65
    return ml_dsa_65.keygen()

def pss():
    return padding.PSS(mgf=padding.MGF1(hashes.SHA256()),salt_length=padding.PSS.DIGEST_LENGTH)

def rsa_sign(key: rsa.RSAPrivateKey, message):
    return key.sign(message,pss(),hashes.SHA256())

def sign(key,message):
    if PROVIDER=="RSA":
        return rsa_sign(key,message)
    from pqcrypto.sign import ml_dsa_65
    return ml_dsa_65.sign(key,message)

def rsa_verify(key: rsa.RSAPublicKey, message, signature):
    key.verify(signature,message,pss(),hashes.SHA256())

def verify(key,message,signature):
    if PROVIDER=="RSA":
        try:
            rsa_verify(key,message,signature)
            return True
        except InvalidSignature:
            return False
    from pqcrypto.sign import ml_dsa_65
    from pqcrypto import InvalidSignatureError
    try:
        ml_dsa_65.verify(key,message,signature)
        return True
    except InvalidSignatureError:
        return False

if __name__=="__main__":
    pub,secret=pair()
    signature=sign(secret,b"invoice")
    if not verify(pub,b"invoice",signature) or verify(pub,b"changed",signature) or verify(pair()[0],b"invoice",signature):
        raise RuntimeError("Signature contract failed")
    print(PROVIDER)
