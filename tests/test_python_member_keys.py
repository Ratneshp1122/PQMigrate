"""Provider-bound member-key discovery and conservative invalidation controls."""
import ast

from pqc_migration_tool.scanner.python_scanner import _CryptoVisitor
from pqc_migration_tool.schema.models import CryptoOperation


def calls(source):
    tree = ast.parse(source)
    visitor = _CryptoVisitor('member_fixture.py', tree)
    visitor.visit(tree)
    return [f for f in visitor.findings if f.match_type == 'linked_call']


SOURCE = '''import nacl.signing
class Key:
    def __init__(self, data):
        self.public, self.private = None, None
        if data:
            self.public = nacl.signing.VerifyKey(data)
    def verify(self, signature, data):
        return self.public.verify(signature + data)
'''


def test_member_key_has_callsite_operation_and_provider_evidence():
    findings = calls(SOURCE)
    assert len(findings) == 1
    assert findings[0].line == 8
    assert findings[0].inference.operation == CryptoOperation.VERIFY
    assert findings[0].pattern.name.startswith('Ed25519')


def test_unknown_write_delete_or_dynamic_mutation_invalidates_member():
    for body in ['self.public = data', 'del self.public', "setattr(self, 'public', data)"]:
        assert calls(SOURCE + f'    def replace(self, data):\n        {body}\n') == []


def test_shadowed_or_missing_provider_cannot_establish_key_identity():
    assert calls(SOURCE.replace('import nacl.signing\n', '')) == []
    assert calls(SOURCE.replace('def __init__(self, data):', 'def __init__(self, data, nacl):')) == []
    assert calls(SOURCE.replace('import nacl.signing', 'import unrelated as nacl')) == []


def test_receiver_rebinding_and_nested_scope_do_not_inherit_identity():
    assert calls(SOURCE.replace('        if data:', '        self = data\n        if data:')) == []
    assert calls(SOURCE.replace('        return self.public.verify(signature + data)',
                                '        def inner(self):\n            return self.public.verify(signature + data)')) == []
    assert calls(SOURCE.replace('            self.public = nacl.signing.VerifyKey(data)',
                                '            def deferred():\n                self.public = nacl.signing.VerifyKey(data)')) == []


def test_other_class_and_incompatible_operation_do_not_share_identity():
    assert calls(SOURCE.replace('self.public.verify(signature + data)', 'self.public.sign(data)')) == []
    other = '\nclass Other:\n    def verify(self, data):\n        self.public.verify(data)\n'
    assert len(calls(SOURCE + other)) == 1


def test_alias_constructor_and_private_signature():
    source = SOURCE.replace('import nacl.signing', 'from nacl.signing import SigningKey as SecretKey')
    source = source.replace('nacl.signing.VerifyKey(data)', 'SecretKey(data)').replace('.verify(signature + data)', '.sign(data)')
    assert calls(source)[0].inference.operation == CryptoOperation.SIGN
