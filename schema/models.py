import json
import uuid
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import List, Optional, Dict, Any

class ProtocolContext(str, Enum):
    JWT = "jwt"
    POSSIBLE_JWT = "possible_jwt"
    SSH = "ssh"
    POSSIBLE_SSH = "possible_ssh"
    TLS = "tls"
    UNKNOWN = "unknown"

class CryptoRole(str, Enum):
    SIGNATURE = "signature"
    KEY_ESTABLISHMENT = "key_establishment"
    KEY_TRANSPORT = "key_transport"
    ENCRYPTION = "encryption"
    AUTHENTICATION = "authentication"
    HASH = "hash"
    MAC = "mac"
    CERTIFICATE_IDENTITY = "certificate_identity"
    UNKNOWN = "unknown"

class CryptoOperation(str, Enum):
    SIGN = "sign"
    VERIFY = "verify"
    ENCRYPT = "encrypt"
    DECRYPT = "decrypt"
    GENERATE = "generate"
    PARSE = "parse"
    EXCHANGE = "exchange"
    ENCAPSULATE = "encapsulate"
    DECAPSULATE = "decapsulate"
    CONFIGURE = "configure"
    UNKNOWN = "unknown"
    HASH = "hash"
    DERIVE = "derive"

class SecurityStatus(str, Enum):
    QUANTUM_VULNERABLE = "quantum_vulnerable"
    QUANTUM_SECURITY_REDUCED = "quantum_security_reduced"
    STANDARDIZED_PQC = "standardized_pqc"
    CONTEXT_DEPENDENT = "context_dependent"
    DEPRECATED_CLASSICALLY = "deprecated_classically"
    UNKNOWN = "unknown"

class ConfidenceLevel(str, Enum):
    DIRECT = "direct"
    INFERRED = "inferred"
    AMBIGUOUS = "ambiguous"

class DecisionOutcome(str, Enum):
    RECOMMEND = "recommend"
    ABSTAIN = "abstain"

class PriorityBand(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    MANUAL_REVIEW = "manual_review"
    UNKNOWN = "unknown"

@dataclass
class CodeLocation:
    file_path: str
    line_number: int
    column: Optional[int] = None
    context_snippet: Optional[str] = None

@dataclass
class CryptoIR:
    """Internal Representation of a Cryptographic usage site."""
    id: str
    primitive_name: str
    location: CodeLocation
    role: CryptoRole
    operation: CryptoOperation
    status: SecurityStatus
    confidence: ConfidenceLevel
    detection_type: str
    
    # D6: Context Tracking
    protocol_context: ProtocolContext = ProtocolContext.UNKNOWN
    context_evidence: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d['role'] = self.role.value
        d['operation'] = self.operation.value
        d['status'] = self.status.value
        d['confidence'] = self.confidence.value
        d['protocol_context'] = self.protocol_context.value
        return d

@dataclass
class PriorityAssessment:
    """Transparent D8 priority axes; this is not a probability or risk score."""
    cryptographic_urgency: PriorityBand
    evidence_strength: ConfidenceLevel
    migration_effort: str
    data_exposure: PriorityBand
    overall_review_priority: PriorityBand
    basis: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'cryptographic_urgency': self.cryptographic_urgency.value,
            'evidence_strength': self.evidence_strength.value,
            'migration_effort': self.migration_effort,
            'data_exposure': self.data_exposure.value,
            'overall_review_priority': self.overall_review_priority.value,
            'basis': list(self.basis),
        }

@dataclass
class DecisionTraceStep:
    stage: str
    result: str
    explanation: str
    facts: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

@dataclass
class DecisionTrace:
    """Deterministic provenance from source observation to advisory decision."""
    trace_id: str
    finding_id: str
    outcome: DecisionOutcome
    source_ref: Dict[str, Any]
    steps: List[DecisionTraceStep] = field(default_factory=list)
    unresolved_fields: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'trace_id': self.trace_id,
            'finding_id': self.finding_id,
            'outcome': self.outcome.value,
            'source_ref': dict(self.source_ref),
            'steps': [step.to_dict() for step in self.steps],
            'unresolved_fields': list(self.unresolved_fields),
        }

@dataclass
class MigrationPlan:
    """A proposed change to migrate a CryptoIR to PQC."""
    target_algorithm: str
    target_standard: str
    patch_available: bool
    requires_manual_intervention: bool
    intervention_reason: Optional[str] = None
    estimated_effort: str = "unknown"
    
    # D7: Originating Rule ID
    rule_id: Optional[str] = None
    rule_version: Optional[str] = None
    blocker_codes: List[str] = field(default_factory=list)
    standard_refs: List[str] = field(default_factory=list)
    priority: Optional[PriorityAssessment] = None
    decision_trace: Optional[DecisionTrace] = None

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data['priority'] = self.priority.to_dict() if self.priority else None
        data['decision_trace'] = self.decision_trace.to_dict() if self.decision_trace else None
        return data

@dataclass
class AssuranceRecord:
    finding: CryptoIR
    plan: Optional[MigrationPlan] = None
    tests_passed: bool = False
    verified_by_human: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            'finding': self.finding.to_dict(),
            'plan': self.plan.to_dict() if self.plan else None,
            'tests_passed': self.tests_passed,
            'verified_by_human': self.verified_by_human
        }

@dataclass
class ProjectReport:
    project_name: str
    scan_timestamp: str
    files_scanned: int
    total_findings: int
    records: List[AssuranceRecord] = field(default_factory=list)
    schema_version: str = "2.2"
    scan_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    scanner_version: str = "0.3.0"
    rules_version: str = "unknown"
    source_commit: Optional[str] = None
    skipped_files: int = 0
    errors: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'schema_version': self.schema_version,
            'scan_id': self.scan_id,
            'scanner_version': self.scanner_version,
            'rules_version': self.rules_version,
            'source_commit': self.source_commit,
            'project_name': self.project_name,
            'scan_timestamp': self.scan_timestamp,
            'files_scanned': self.files_scanned,
            'skipped_files': self.skipped_files,
            'total_findings': self.total_findings,
            'errors': self.errors,
            'records': [r.to_dict() for r in self.records]
        }
    
    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2)
