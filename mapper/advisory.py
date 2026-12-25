"""Versioned role-specific review actions. No deployment or mutation authority."""
import re,hashlib,json
from datetime import date
from pathlib import Path
RULES=json.loads(Path(__file__).with_name('advisory.json').read_text())
def fingerprint(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def evaluate(f,context=None):
    c=context or {}
    role=f.get('role','unknown')
    name=f.get('primitive_name','').upper().removesuffix(' (GO STDLIB)')
    match=re.fullmatch(r'SHA(?:1|224|256|384|512)WITH(RSA|ECDSA)',name)
    if match:name=match[1]
    policy=RULES['roles'].get(role)
    allowed=bool(policy and name in policy['names'] and f.get('operation') in policy['operations']
                 and f.get('detection_type')=='linked_operation'
                 and f.get('confidence') in ('direct','inferred'))
    row=dict(version=RULES['version'],role=role,algorithm=name,decision='ABSTAIN',target=None,
             blockers=[],source=f.get('location'),rule_hash=fingerprint(RULES),allow_write=False)
    if not allowed:
        row['blockers'].append('Insufficient role, operation or algorithm evidence')
        return row
    row.update(decision='REVIEW',target=policy['action'],reference=policy['reference'])
    return checks(row,c) if 'checks' in globals() else row

def supported(c,target):
    """Require exactly one time-bounded, observed provider record and matching configured version."""
    providers=[p for p in c.get('providers',[]) if p.get('name')==c.get('provider') and
               p.get('version')==c.get('version') and p.get('algorithm')==target]
    if len(providers)!=1 or not c.get('provider') or not c.get('version'):return False
    p=providers[0]
    try:
        return bool(p.get('verified') is True and p.get('evidence') and
            date.fromisoformat(p['observed'])<=date.fromisoformat(c['as_of'])<date.fromisoformat(p['expires']))
    except (TypeError,ValueError,KeyError):return False

PROTOCOL={'jwt':('registered_identifier','issuer','verifiers','jwks_rotation'),
          'tls':('negotiated_group','peer_support','downgrade_policy','certificate_chain'),
          'detached':('verifiers','message_format'),
          'kem':('peer_support','authenticated_channel','key_derivation'),
          'pki':('issuer','trust_store','chain_limits','revocation')}

def protocol_gaps(c):
    keys=PROTOCOL.get(c.get('protocol'))
    return [k for k in keys if c.get(k) is not True] if keys else ['unverified protocol']

def checks(row,c):
    gaps=row['blockers']
    gaps.extend(protocol_gaps(c))
    allowed={'signature':'detached','key_establishment':'kem'}
    if row['role'] not in allowed or c.get('protocol')!=allowed.get(row['role']):
        gaps.append('Manual design and consumer review')
    if not supported(c,row['target']):gaps.append('Unverified provider')
    for k in ('key_distribution','key_usage','rollback','storage','wire_size','consumer_tests'):
        if c.get(k) is not True:gaps.append(k)
    if c.get('certificate_required') is not False:
        for k in ('chain_validated','issuer_ready','trust_store','certificate_size'):
            if c.get(k) is not True:gaps.append(k)
    if not gaps: row['decision']='LAB_CANDIDATE'
    return row
