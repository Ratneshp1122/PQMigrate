package fixture

import (
	"crypto/aes"
	"crypto/cipher"
	"crypto/rsa"
	"crypto/sha256"
)

func contentCipher(key []byte) (cipher.Block, error) {
	return aes.NewCipher(key)
}

type recipient struct {
	encryptedKey []byte
}

func seal(pub *rsa.PublicKey, cek []byte) (recipient, cipher.Block, error) {
	block, _ := contentCipher(cek)
	wrapped, err := rsa.EncryptOAEP(sha256.New(), nil, pub, cek, nil)
	return recipient{encryptedKey: wrapped}, block, err
}

func open(priv *rsa.PrivateKey, entry recipient) (cipher.Block, error) {
	cek, err := rsa.DecryptOAEP(sha256.New(), nil, priv, entry.encryptedKey, nil)
	block, _ := contentCipher(cek)
	return block, err
}

func unrelated(pub *rsa.PublicKey, cek, actualKey []byte) ([]byte, error) {
	block, _ := contentCipher(actualKey)
	wrapped, err := rsa.EncryptOAEP(sha256.New(), nil, pub, cek, nil)
	_ = block
	return wrapped, err
}

func dynamic(priv *rsa.PrivateKey, entry recipient, contentCipher func([]byte) (cipher.Block, error)) (cipher.Block, error) {
	cek, err := rsa.DecryptOAEP(sha256.New(), nil, priv, entry.encryptedKey, nil)
	block, _ := contentCipher(cek)
	return block, err
}
