"""Lexical inventory only. No role inference, risk claims or target execution."""
import re
from pathlib import Path

RULES = {
    ".c": ("C",r"(?:EVP_(?:DigestSignInit|DigestVerifyInit|EncryptInit_ex|DecryptInit_ex|PKEY_derive)|SSL_CTX_new|RSA_sign|RSA_verify|crypto_sign_detached|crypto_box_easy|mbedtls_(?:rsa_pkcs1_sign|ssl_setup)|sodium_init|wc_RsaSSL_Sign)"),
    ".cpp": ("C++",r"(?:CryptoPP::(?:RSA|SHA256)|Botan::(?:PK_Signer|PK_Verifier)|EVP_(?:DigestSignInit|DigestVerifyInit|EncryptInit_ex|PKEY_derive)|SSL_CTX_new|crypto_sign_detached)"),
}
for ext in (".cc",".cxx",".hpp",".h"):
    RULES[ext]=RULES[".cpp" if ext!=".h" else ".c"]
RULES[".cs"]=("C#",r"(?:(?:RSA|ECDsa|Aes|SHA256)\.Create|X509Certificate2|SslStream|SignedCms|SHA256\.HashData)")
RULES[".kt"]=("Kotlin",r"(?:(?:Cipher|Signature|KeyStore|KeyPairGenerator|Mac|MessageDigest|KeyAgreement)\.getInstance|KeyGenParameterSpec\.Builder)")
RULES.update({
    ".swift":("Swift",r"(?:SHA256\.hash|P256\.Signing\.PrivateKey|AES\.GCM\.seal|SecKeyCreateSignature)"),
    ".php":("PHP",r"(?:openssl_sign|openssl_verify|openssl_encrypt|openssl_decrypt|sodium_crypto_sign_detached|hash_hmac)"),
    ".rb":("Ruby",r"(?:OpenSSL::(?:PKey::(?:RSA|EC)\.new|Cipher\.new|HMAC\.digest))"),
    ".dart":("Dart",r"(?:sha256\.convert|Hmac|Ed25519|X25519|AesGcm\.with256bits)")
})
# Strings are blanked before matching call syntax. Lexical candidates can include
# declarations, macros, inactive branches and unrelated same-name methods.
TOKENS = re.compile(r'''/\*[\s\S]*?(?:\*/|\Z)|//[^\n]*|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*' ''',re.X)


def leads(path,source):
    ext=Path(path).suffix.lower()
    if ext not in RULES:
        return
    language,pattern=RULES[ext]
    raw=TOKENS.sub(lambda m:"\n"*m[0].count("\n")+" ",source)
    for number,line in enumerate(raw.splitlines(),1):
        if line.lstrip().startswith("#"):
            continue
        for m in re.finditer(r"(?<![\w:])("+pattern+r")\s*(?=[(<]|[ \t]+\w+)",line):
            yield dict(path=path,line=number,language=language,api=m[1],classification="inventory_lead")


def inventory(tree,items,progress,errors):
    found=[]
    counts={}
    for item in items:
        path=item["path"]
        suffix=Path(path).suffix.lower()
        if suffix not in RULES:
            continue
        lang=RULES[suffix][0]
        try:
            records=list(leads(path,(tree/path).read_text("utf8")))
            counts[lang]=counts.get(lang,0)+1
            found.extend(records)
        except (UnicodeError,OSError):
            errors.append(path+": inventory file unreadable")
        # Inventory-only file counts remain separate from semantic scans.
    return {"files":counts,"leads":found,"scope":"Lexical leads only. Requires review."}
