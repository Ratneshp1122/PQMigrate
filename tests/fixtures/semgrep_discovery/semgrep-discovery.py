from cryptography.hazmat.primitives.asymmetric import rsa
key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
# ruleid: python-crypto-method-candidate
key.sign(b'message', None, None)
# ruleid: python-crypto-method-candidate
key.public_key().verify(b'signature', b'message', None, None)
# ok: python-crypto-method-candidate
text = 'key.sign(message)'
# Intentional receiver-identity false positive of this method baseline:
# ruleid: python-crypto-method-candidate
unrelated.sign('form')
