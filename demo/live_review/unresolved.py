"""An inventory lead alone does not establish a cryptographic role."""
from cryptography.hazmat.primitives.asymmetric import rsa

def wrapped_operation(unknown_receiver, data):
    return unknown_receiver.encrypt(data)
