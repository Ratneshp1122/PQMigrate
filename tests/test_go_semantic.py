from pathlib import Path

from pqc_migration_tool.report.generator import build_project_report
from pqc_migration_tool.resolver.go_semantic import (
    go_semantic_parser_available,
    infer_go_rsa_operations,
    infer_go_rsa_usage,
)
from pqc_migration_tool.risk.scorer import score_system
from pqc_migration_tool.scanner.go_scanner import scan_go_directory, scan_go_file
from pqc_migration_tool.schema.models import (
    ConfidenceLevel,
    CryptoOperation,
    CryptoRole,
)

FIXTURES = Path(__file__).parent / "fixtures" / "go_semantic"


def test_ecdsa_alias_is_scoped_and_shadowed_calls_are_excluded(tmp_path):
    path = tmp_path / "signatures.go"
    path.write_text('''package sample
import ec "crypto/ecdsa"
func check(k *ec.PublicKey, digest, sig []byte) bool {
    return ec.VerifyASN1(k, digest, sig)
}
func other(ec customVerifier) { ec.VerifyASN1(k, digest, sig) }
func fake() { ec := customSigner{}; ec.Sign(random, k, digest) }
func unrelated() { otherpkg.Sign(random, k, digest) }
''')
    linked = [f for f in scan_go_directory(str(tmp_path)) if f.match_type == "linked_call"]
    assert [(f.line, f.inference.operation) for f in linked] == [(4, CryptoOperation.VERIFY)]


def _infer_fixture(name: str):
    path = FIXTURES / name
    return infer_go_rsa_usage(path.read_text(encoding="utf-8"), str(path))


def test_go_parser_dependency_is_available() -> None:
    assert go_semantic_parser_available()


def test_alias_import_links_generated_key_to_signature() -> None:
    result = _infer_fixture("rsa_signature.go")

    assert result.role == CryptoRole.SIGNATURE
    assert result.operation == CryptoOperation.SIGN
    assert result.confidence == ConfidenceLevel.DIRECT
    assert "SignPSS consumes tracked RSA private key 'key'" in result.evidence


def test_links_rsa_encryption_to_crypto_rand_session_secret() -> None:
    result = _infer_fixture("rsa_key_transport.go")

    assert result.role == CryptoRole.KEY_TRANSPORT
    assert result.operation == CryptoOperation.ENCRYPT
    assert result.confidence == ConfidenceLevel.DIRECT
    assert "encrypts tracked session secret 'sessionKey'" in result.evidence


def test_import_only_abstains() -> None:
    result = _infer_fixture("rsa_import_only.go")

    assert result.role == CryptoRole.UNKNOWN
    assert result.operation == CryptoOperation.UNKNOWN
    assert result.confidence == ConfidenceLevel.AMBIGUOUS
    assert "no supported RSA operation" in result.evidence


def test_typed_rsa_parameter_links_method_signature() -> None:
    source = r'''
package demo
import (
    "crypto"
    "crypto/rand"
    "crypto/rsa"
)
func sign(key *rsa.PrivateKey, digest []byte) ([]byte, error) {
    return key.Sign(rand.Reader, digest, crypto.SHA256)
}
'''
    result = infer_go_rsa_usage(source, "typed-parameter.go")

    assert result.role == CryptoRole.SIGNATURE
    assert result.operation == CryptoOperation.SIGN
    assert result.confidence == ConfidenceLevel.DIRECT


def test_go_jwt_wrappers_report_package_rsa_operations(tmp_path: Path) -> None:
    path = tmp_path / "jwt_wrapper.go"
    path.write_text('''
package demo
import ("crypto/rand"; crsa "crypto/rsa")
func sign(input any, digest []byte) ([]byte, error) {
    var key *crsa.PrivateKey
    var ok bool
    if key, ok = input.(*crsa.PrivateKey); !ok { return nil, nil }
    return crsa.SignPKCS1v15(rand.Reader, key, 0, digest)
}
func verify(input any, digest, sig []byte) error {
    var key *crsa.PublicKey
    switch typed := input.(type) {
    case *crsa.PublicKey:
        key = typed
    default:
        return nil
    }
    return crsa.VerifyPSS(key, 0, digest, sig, nil)
}
''', encoding="utf-8")

    findings = scan_go_file(str(path))
    linked = [f.match_text for f in findings if f.match_type == "linked_call"]
    assert linked == ["crsa.SignPKCS1v15()", "crsa.VerifyPSS()"]


def test_go_rsa_local_shadow_does_not_link_signature() -> None:
    source = '''
package demo
import "crypto/rsa"
func verify(input any) {
    var key *rsa.PublicKey
    switch key := input.(type) {
    case int:
        rsa.VerifyPSS(key, 0, nil, nil, nil)
    }
}
'''
    assert not infer_go_rsa_operations(source)


def test_go_jwe_session_key_api_distinguishes_generic_decryption() -> None:
    source = '''
package demo
import ("crypto/rsa"; "crypto/sha256")
type recipient struct { privateKey *rsa.PrivateKey }
func (r recipient) unwrap(wrapped []byte, cek []byte) error {
    return rsa.DecryptPKCS1v15SessionKey(nil, r.privateKey, wrapped, cek)
}
func (r recipient) generic(wrapped []byte) ([]byte, error) {
    cek, err := rsa.DecryptOAEP(sha256.New(), nil, r.privateKey, wrapped, nil)
    return cek, err
}
'''
    unwrap, generic = infer_go_rsa_operations(source)
    assert unwrap.operation == generic.operation == CryptoOperation.DECRYPT
    assert unwrap.role == CryptoRole.KEY_TRANSPORT
    assert unwrap.confidence == ConfidenceLevel.DIRECT
    assert generic.role == CryptoRole.UNKNOWN


def test_go_jwe_content_cipher_helper_supplies_key_role() -> None:
    path = FIXTURES / "rsa_jwe_content_key.go"
    wrap, unwrap, unrelated, dynamic = infer_go_rsa_operations(path.read_text(encoding="utf-8"))
    assert [item.role for item in (wrap, unwrap, unrelated, dynamic)] == [
        CryptoRole.KEY_TRANSPORT, CryptoRole.KEY_TRANSPORT, CryptoRole.UNKNOWN, CryptoRole.UNKNOWN,
    ]
    assert all("AES cipher construction at line" in item.evidence for item in (wrap, unwrap))


def test_go_jwe_cross_file_receiver_requires_content_key_flow(tmp_path: Path) -> None:
    caller = '''
package fixture
import "crypto/rsa"
type recipientInfo struct { encryptedKey []byte }
type keyDecrypter interface { decryptKey(*recipientInfo) ([]byte, error) }
func newDecrypter(input any) (keyDecrypter, error) {
    switch key := input.(type) {
    case *rsa.PrivateKey:
        return &rsaRecipient{privateKey: key}, nil
    }
    return nil, nil
}
func read(input any, entry *recipientInfo, aad, payload []byte) ([]byte, error) {
    recipient, err := newDecrypter(input)
    if err != nil { return nil, err }
    cipher := getContentCipher()
    cek, err := recipient.decryptKey(entry)
    if err != nil { return nil, err }
    data, err := cipher.decrypt(cek, aad, payload)
    return data, err
}
'''
    impl = '''
package fixture
import ("crypto/rsa"; "crypto/sha256"; "crypto/aes"; "crypto/cipher")
type rsaRecipient struct { privateKey *rsa.PrivateKey }
func (r rsaRecipient) decryptKey(entry *recipientInfo) ([]byte, error) {
    return r.unwrap(entry.encryptedKey)
}
func (r rsaRecipient) unwrap(encrypted []byte) ([]byte, error) {
    return rsa.DecryptOAEP(sha256.New(), nil, r.privateKey, encrypted, nil)
}
type contentCipher interface { decrypt(key, aad, payload []byte) ([]byte, error) }
type payloadCipher struct{}
func getContentCipher() contentCipher { return payloadCipher{} }
func (p payloadCipher) getAead(key []byte) (cipher.AEAD, error) {
    block, err := aes.NewCipher(key)
    if err != nil { return nil, err }
    return cipher.NewGCM(block)
}
func (p payloadCipher) decrypt(key, aad, payload []byte) ([]byte, error) {
    aead, err := p.getAead(key)
    if err != nil { return nil, err }
    return aead.Open(nil, payload[:12], payload[12:], aad)
}
'''
    (tmp_path / "impl.go").write_text(impl, encoding="utf-8")
    path = tmp_path / "caller.go"
    for source, role in [
        (caller, CryptoRole.KEY_TRANSPORT),
        (caller.replace("cipher.decrypt(cek,", "cipher.decrypt(aad,"), CryptoRole.UNKNOWN),
        (caller.replace("return &rsaRecipient{privateKey: key}, nil", "return nil, nil"), CryptoRole.UNKNOWN),
    ]:
        path.write_text(source, encoding="utf-8")
        report = build_project_report(score_system(str(tmp_path), scan_go_directory(str(tmp_path)), 2))
        result, = [r for r in report.records if r.finding.operation == CryptoOperation.DECRYPT]
        assert result.finding.role == role
        assert result.plan.requires_manual_intervention


def test_go_jwe_cross_file_sender_requires_shared_cipher_key(tmp_path: Path) -> None:
    caller = '''
package fixture
import "crypto/rsa"
type recipientInfo struct { encryptedKey []byte }
type keyEncrypter interface { encryptKey([]byte, string) (recipientInfo, error) }
type recipientKeyInfo struct { keyEncrypter keyEncrypter; keyAlg string }
type recipientConfig struct { Algorithm string; Key any }
type keyGenerator interface { genKey() ([]byte, string, error) }
type sender struct {
    cipher contentCipher
    recipients []recipientKeyInfo
    keyGenerator keyGenerator
}
func newSender() *sender { return &sender{cipher: getContentCipher()} }
func choose(alg string, input any) (recipientKeyInfo, error) {
    switch key := input.(type) {
    case *rsa.PublicKey:
        return makeRSA(alg, key)
    }
    return recipientKeyInfo{}, nil
}
func (s *sender) addRecipient(cfg recipientConfig) error {
    rec, err := choose(cfg.Algorithm, cfg.Key)
    if err != nil { return err }
    s.recipients = append(s.recipients, rec)
    return nil
}
func (s *sender) seal(aad, payload []byte) ([]recipientInfo, []byte, error) {
    cek, _, err := s.keyGenerator.genKey()
    if err != nil { return nil, nil, err }
    output := make([]recipientInfo, len(s.recipients))
    for i, item := range s.recipients {
        rec, err := item.keyEncrypter.encryptKey(cek, item.keyAlg)
        if err != nil { return nil, nil, err }
        output[i] = rec
    }
    ciphertext, err := s.cipher.encrypt(cek, aad, payload)
    return output, ciphertext, err
}
'''
    impl = '''
package fixture
import ("crypto/rsa"; "crypto/sha256"; "crypto/aes"; "crypto/cipher")
type rsaRecipient struct { publicKey *rsa.PublicKey }
func makeRSA(alg string, key *rsa.PublicKey) (recipientKeyInfo, error) {
    return recipientKeyInfo{keyEncrypter: &rsaRecipient{publicKey: key}, keyAlg: alg}, nil
}
func (r rsaRecipient) encryptKey(key []byte, alg string) (recipientInfo, error) {
    wrapped, err := r.wrap(key, alg)
    return recipientInfo{encryptedKey: wrapped}, err
}
func (r rsaRecipient) wrap(key []byte, alg string) ([]byte, error) {
    return rsa.EncryptOAEP(sha256.New(), nil, r.publicKey, key, nil)
}
type contentCipher interface { encrypt(key, aad, payload []byte) ([]byte, error) }
type payloadCipher struct{}
func getContentCipher() contentCipher { return payloadCipher{} }
func (p payloadCipher) getAead(key []byte) (cipher.AEAD, error) {
    block, err := aes.NewCipher(key)
    if err != nil { return nil, err }
    return cipher.NewGCM(block)
}
func (p payloadCipher) encrypt(key, aad, payload []byte) ([]byte, error) {
    aead, err := p.getAead(key)
    if err != nil { return nil, err }
    nonce := make([]byte, aead.NonceSize())
    return aead.Seal(nil, nonce, payload, aad), nil
}
'''
    (tmp_path / "impl.go").write_text(impl, encoding="utf-8")
    path = tmp_path / "caller.go"
    for source, role in [
        (caller, CryptoRole.KEY_TRANSPORT),
        (caller.replace("s.cipher.encrypt(cek,", "s.cipher.encrypt(aad,"), CryptoRole.UNKNOWN),
        (caller.replace("return makeRSA(alg, key)", "return recipientKeyInfo{}, nil"), CryptoRole.UNKNOWN),
    ]:
        path.write_text(source, encoding="utf-8")
        report = build_project_report(score_system(str(tmp_path), scan_go_directory(str(tmp_path)), 2))
        result, = [r for r in report.records if r.finding.operation == CryptoOperation.ENCRYPT]
        assert result.finding.role == role
        assert result.plan.requires_manual_intervention


def test_unrelated_key_does_not_infer_role() -> None:
    source = r'''
package demo
import (
    "crypto/rand"
    "crypto/rsa"
)
func sign(other *rsa.PrivateKey, digest []byte) ([]byte, error) {
    generatedButUnused, _ := rsa.GenerateKey(rand.Reader, 2048)
    _ = generatedButUnused
    return rsa.SignPSS(rand.Reader, other, 0, digest, nil)
}
'''
    # Explicitly typed parameters are valid semantic evidence, so make the
    # unrelated key untyped through an interface boundary instead.
    source = source.replace("other *rsa.PrivateKey", "other interface{}").replace(
        "rsa.SignPSS(rand.Reader, other,", "rsa.SignPSS(rand.Reader, other.(*rsa.PrivateKey),"
    )
    result = infer_go_rsa_usage(source, "unrelated.go")

    assert result.role == CryptoRole.UNKNOWN


def test_import_alias_shadowing_abstains() -> None:
    source = r'''
package demo
import crsa "crypto/rsa"
type fakeRSA struct{}
func (fakeRSA) SignPSS(...interface{}) ([]byte, error) { return nil, nil }
func sign() {
    crsa := fakeRSA{}
    _, _ = crsa.SignPSS(nil)
}
'''
    result = infer_go_rsa_usage(source, "shadow.go")

    assert result.role == CryptoRole.UNKNOWN


def test_conflicting_roles_abstain() -> None:
    source = r'''
package demo
import (
    "crypto/rand"
    "crypto/rsa"
    "crypto/sha256"
)
func mixed(digest []byte) {
    key, _ := rsa.GenerateKey(rand.Reader, 2048)
    _, _ = rsa.SignPSS(rand.Reader, key, 0, digest, nil)
    sessionKey := make([]byte, 32)
    _, _ = rand.Read(sessionKey)
    _, _ = rsa.EncryptOAEP(sha256.New(), rand.Reader, &key.PublicKey, sessionKey, nil)
}
'''
    result = infer_go_rsa_usage(source, "mixed.go")

    assert result.role == CryptoRole.UNKNOWN
    assert "Conflicting Go RSA roles observed" in result.evidence


def test_malformed_source_fails_closed() -> None:
    result = infer_go_rsa_usage(
        'package demo\nimport "crypto/rsa"\nfunc broken( {',
        "broken.go",
    )

    assert result.role == CryptoRole.UNKNOWN
    assert "parsing failed" in result.evidence


def test_project_report_uses_go_semantic_role(tmp_path: Path) -> None:
    path = tmp_path / "sign.go"
    path.write_text(r'''
package demo
import (
    "crypto/rand"
    "crypto/rsa"
)
func sign(digest []byte) ([]byte, error) {
    key, _ := rsa.GenerateKey(rand.Reader, 2048)
    return rsa.SignPSS(rand.Reader, key, 0, digest, nil)
}
''', encoding="utf-8")

    findings = scan_go_file(str(path))
    summary = score_system(str(tmp_path), findings, files_scanned=1)
    report = build_project_report(summary)

    rsa_records = [
        record for record in report.records
        if "rsa" in record.finding.primitive_name.lower()
    ]
    assert len(rsa_records) == 3
    import_record = next(record for record in rsa_records if record.finding.detection_type == "import_lead")
    call_record = next(record for record in rsa_records if record.finding.detection_type == "linked_operation")
    generate_record = next(
        record for record in rsa_records
        if record.finding.operation == CryptoOperation.GENERATE
    )
    assert import_record.finding.role == CryptoRole.UNKNOWN
    assert call_record.finding.role == CryptoRole.SIGNATURE
    assert call_record.finding.location.line_number == 9
    assert call_record.finding.location.column > 0
    assert generate_record.finding.role == CryptoRole.UNKNOWN
    assert generate_record.finding.detection_type == "operation_candidate"
    assert generate_record.plan.requires_manual_intervention is True


def test_go_mixed_roles_are_separate_call_observations(tmp_path: Path) -> None:
    source = r'''
package demo
import (
    "crypto/rand"
    "crypto/rsa"
    "crypto/sha256"
)
func mixed(digest []byte) {
    key, _ := rsa.GenerateKey(rand.Reader, 2048)
    _, _ = rsa.SignPSS(rand.Reader, key, 0, digest, nil)
    sessionKey := make([]byte, 32)
    _, _ = rand.Read(sessionKey)
    _, _ = rsa.EncryptOAEP(sha256.New(), rand.Reader, &key.PublicKey, sessionKey, nil)
}
'''
    path = tmp_path / "mixed.go"
    path.write_text(source, encoding="utf-8")
    operations = infer_go_rsa_operations(source, str(path))
    assert {(item.role, item.operation) for item in operations} == {
        (CryptoRole.UNKNOWN, CryptoOperation.GENERATE),
        (CryptoRole.SIGNATURE, CryptoOperation.SIGN),
        (CryptoRole.KEY_TRANSPORT, CryptoOperation.ENCRYPT),
    }
    findings = scan_go_file(str(path))
    report = build_project_report(score_system(str(tmp_path), findings, files_scanned=1))
    rsa_records = [record for record in report.records if "rsa" in record.finding.primitive_name.lower()]
    assert sum(record.finding.detection_type == "import_lead" for record in rsa_records) == 1
    assert {record.finding.role for record in rsa_records if record.finding.detection_type == "linked_operation"} == {
        CryptoRole.SIGNATURE, CryptoRole.KEY_TRANSPORT
    }


def test_go_import_only_does_not_create_linked_operation(tmp_path: Path) -> None:
    path = tmp_path / "unused.go"
    path.write_text('package demo\nimport "crypto/rsa"\n', encoding="utf-8")
    findings = scan_go_file(str(path))
    report = build_project_report(score_system(str(tmp_path), findings, files_scanned=1))
    rsa_records = [record for record in report.records if "rsa" in record.finding.primitive_name.lower()]
    assert len(rsa_records) == 1
    assert rsa_records[0].finding.detection_type == "import_lead"
    assert rsa_records[0].finding.role == CryptoRole.UNKNOWN


def test_go_key_reassignment_invalidates_linked_role() -> None:
    source = r'''
package demo
import (
    "crypto/rand"
    "crypto/rsa"
)
func sign(digest []byte, replacement interface{}) {
    key, _ := rsa.GenerateKey(rand.Reader, 2048)
    key = replacement
    _, _ = rsa.SignPSS(rand.Reader, key, 0, digest, nil)
}
'''
    assert [(item.role, item.operation) for item in infer_go_rsa_operations(source, "reassigned.go")] == [
        (CryptoRole.UNKNOWN, CryptoOperation.GENERATE)
    ]


def test_go_rsa_generation_calls_are_distinct_candidates_and_shadowed_alias_is_ignored(
    tmp_path: Path,
) -> None:
    source = r'''
package demo
import (
    "crypto/rand"
    crsa "crypto/rsa"
)
func generate() {
    _, _ = crsa.GenerateKey(rand.Reader, 2048)
    _, _ = crsa.GenerateMultiPrimeKey(rand.Reader, 3, 2048)
}
'''
    path = tmp_path / "generate.go"
    path.write_text(source, encoding="utf-8")
    report = build_project_report(
        score_system(str(tmp_path), scan_go_file(str(path)), files_scanned=1)
    )
    candidates = [
        record for record in report.records
        if record.finding.operation == CryptoOperation.GENERATE
    ]
    assert len(candidates) == 2
    assert {record.finding.location.line_number for record in candidates} == {8, 9}
    assert all(record.finding.detection_type == "operation_candidate" for record in candidates)
    assert all(record.finding.role == CryptoRole.UNKNOWN for record in candidates)
    assert all(record.plan.requires_manual_intervention for record in candidates)

    shadowed = source.replace(
        "    _, _ = crsa.GenerateKey(rand.Reader, 2048)",
        "    crsa := fakeRSA{}\n    _, _ = crsa.GenerateKey(rand.Reader, 2048)",
    ).replace(
        "func generate() {",
        "type fakeRSA struct{}\nfunc (fakeRSA) GenerateKey(...interface{}) (interface{}, error) { return nil, nil }\nfunc (fakeRSA) GenerateMultiPrimeKey(...interface{}) (interface{}, error) { return nil, nil }\nfunc generate() {",
    )
    assert infer_go_rsa_operations(shadowed, "shadowed.go") == []


def test_go_typed_receiver_field_links_signature() -> None:
    source = r'''
package demo
import (
    "crypto/rand"
    "crypto/rsa"
)
type signer struct { privateKey *rsa.PrivateKey }
func (ctx signer) sign(digest []byte) {
    _, _ = rsa.SignPSS(rand.Reader, ctx.privateKey, 0, digest, nil)
}
'''
    results = infer_go_rsa_operations(source, "typed-field.go")
    assert len(results) == 1
    assert results[0].role == CryptoRole.SIGNATURE
    assert "ctx.privateKey" in results[0].evidence


def test_go_receiver_field_mutation_abstains() -> None:
    source = r'''
package demo
import (
    "crypto/rand"
    "crypto/rsa"
)
type signer struct { privateKey *rsa.PrivateKey }
func (ctx *signer) sign(digest []byte) {
    ctx.privateKey = nil
    _, _ = rsa.SignPSS(rand.Reader, ctx.privateKey, 0, digest, nil)
}
'''
    assert infer_go_rsa_operations(source, "mutated-field.go") == []


def test_go_rsa_encrypt_without_secret_proof_abstains_on_role(tmp_path: Path) -> None:
    source = r'''
package demo
import (
    "crypto/rand"
    "crypto/rsa"
    "crypto/sha256"
)
func encrypt(key *rsa.PublicKey, data []byte) {
    _, _ = rsa.EncryptOAEP(sha256.New(), rand.Reader, key, data, nil)
}
'''
    path = tmp_path / "ambiguous.go"
    path.write_text(source, encoding="utf-8")
    findings = scan_go_file(str(path))
    report = build_project_report(score_system(str(tmp_path), findings, files_scanned=1))
    call = next(record for record in report.records if record.finding.location.line_number == 9)
    assert call.finding.role == CryptoRole.UNKNOWN
    assert call.finding.operation == CryptoOperation.ENCRYPT
    assert call.finding.detection_type == "operation_candidate"
    assert call.plan.requires_manual_intervention is True


def test_go_report_distinguishes_generic_decrypt_from_key_unwrap(tmp_path: Path) -> None:
    source = r'''
package demo
import (
    "crypto/rand"
    "crypto/rsa"
    "crypto/sha256"
)
type decryptor struct { privateKey *rsa.PrivateKey }
func (ctx decryptor) decrypt(ciphertext []byte, key []byte) {
    _, _ = rsa.DecryptOAEP(sha256.New(), rand.Reader, ctx.privateKey, ciphertext, nil)
    _ = rsa.DecryptPKCS1v15SessionKey(rand.Reader, ctx.privateKey, ciphertext, key)
}
'''
    path = tmp_path / "decrypt.go"
    path.write_text(source, encoding="utf-8")
    report = build_project_report(score_system(str(tmp_path), scan_go_file(str(path)), files_scanned=1))
    calls = [
        record for record in report.records
        if record.finding.operation == CryptoOperation.DECRYPT
    ]
    assert len(calls) == 2
    assert {record.finding.location.line_number: record.finding.role for record in calls} == {
        10: CryptoRole.UNKNOWN,
        11: CryptoRole.KEY_TRANSPORT,
    }
    assert all(record.plan.requires_manual_intervention for record in calls)
