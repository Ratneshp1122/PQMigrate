from pqc_migration_tool.scanner.go_scanner import scan_go_directory


def test_go_package_paths(tmp_path):
    (tmp_path/"crypto.go").write_text("""package demo
import ed "crypto/ed25519"
func validate(m []byte) bool { return ed.Verify(nil,m,nil) }
type Key struct{}
func (k *Key) Check(m []byte) bool { return validate(m) }
""")
    (tmp_path/"api.go").write_text("""package demo
type Checker interface { Check([]byte) bool }
func through(c Checker,m []byte) bool { return c.Check(m) }
func forward(m []byte) bool {return validate(m)}
""")
    (tmp_path/"run.go").write_text("""package demo
func run(){through(&Key{},nil);forward(nil)}
func local(){var c Checker = &Key{}; c.Check(nil)}
func reassigned(other Checker){var c Checker = &Key{}; c = other; c.Check(nil)}
func shadow(validate func([]byte) bool){validate(nil)}
func missing(c Checker){through(c,nil)}
func wrong(){through(Key{},nil)}
""")
    (tmp_path/"foreign.go").write_text("package foreign\nfunc fake(){validate(nil)}")
    (tmp_path/"internal").mkdir()
    (tmp_path/"internal"/"other.go").write_text("package demo\nfunc fake(){validate(nil)}")
    def evidence():
        records = [f for f in scan_go_directory(str(tmp_path)) if f.match_type == "linked_call"]
        assert len(records) == 1
        return records[0].inference.evidence
    result = evidence()
    assert "forward at run.go:2:" in result and "validate at api.go:4:" in result
    assert "through at run.go:2:" in result and "Checker.Check at api.go:3:" in result
    assert "Checker.Check at run.go:3:" in result and "via Key" in result
    assert all(f"run.go:{n}:" not in result for n in range(4,8))
    assert "foreign.go" not in result and "other.go" not in result
    (tmp_path/"dup.go").write_text("package demo\nfunc validate(m []byte) bool{return false}")
    assert "Go caller paths" not in evidence()


def test_cross_file_signer_field(tmp_path):
    (tmp_path/"type.go").write_text("""package demo
import c "crypto"
type Client struct { signer c.Signer }
""")
    (tmp_path/"use.go").write_text("""package demo
func (s *Client) Send(){ s.signer.Sign(nil,nil,nil) }
func (s *Client) Shadow(){ if true { s := other; s.signer.Sign(nil,nil,nil) } }
func (s *Client) Wrong(){ s.other.Sign(nil,nil,nil) }
""")
    records = [f for f in scan_go_directory(str(tmp_path)) if f.match_type == "linked_call"]
    assert len(records) == 1 and records[0].line == 2
    assert "type.go:3" in records[0].inference.evidence
    assert "Concrete algorithm unknown" in records[0].inference.evidence
