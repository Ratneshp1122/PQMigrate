package fixture
import "crypto/rsa"
func examples() {
    // ruleid: go-rsa-call-candidate
    rsa.SignPSS(nil, nil, 0, nil, nil)
    // ruleid: go-rsa-call-candidate
    rsa.EncryptOAEP(nil, nil, nil, nil, nil)
    // ok: go-rsa-call-candidate
    println("rsa.SignPSS(nil)")
}
