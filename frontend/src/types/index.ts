export interface User { id: number; email: string; role: string }
export interface Coverage { inventory: number; candidates: number; linked: number; answered: number }
export interface ScanRecord {
  coverage?: Coverage;
  id: number; projectName: string; githubUrl: string; targetId: string;
  status: string; stage: string; filesScanned: number; totalFindings: number;
  progressFiles: number; progressFindings: number; attempts: number;
  createdAt: string; completedAt: string | null; failureReason?: string; reportSha256?: string;
}
export interface Finding {
  id: number; primitiveName: string; filePath: string; lineNumber: number;
  role: string; operation: string; status: string; confidence: string; detectionType: string;
  targetAlgorithm: string; targetStandard: string; patchAvailable: boolean;
  requiresManualIntervention: boolean; interventionReason: string | null;
}
export interface CanonicalRecord {
  finding: { id: string; primitive_name: string; role: string; operation: string; status: string;
    confidence: string; detection_type: string; protocol_context: string;
    location: { file_path: string; line_number: number; column: number; context_snippet: string } };
  plan: { target_algorithm: string; target_standard: string; rule_id: string; rule_version: string;
    blocker_codes: string[]; intervention_reason: string; requires_manual_intervention: boolean;
    priority?: { overall_review_priority: string; basis: string[] };
    decision_trace?: { outcome: string; unresolved_fields: string[]; steps: unknown[] } } | null;
  source_evidence?: { file_sha256: string; start_line: number; lines: string[] };
}
export interface ScanDetail {
  scan: ScanRecord; findings: Finding[];
  report: {
    language_inventory?: {files:Record<string, number>; leads:{path:string;line:number;language:string;api:string}[]};
    evidence_graph?: {source:string;relation:string;target:string}[];
    business_review?: {score?:number; factors?: Record<string,number>; migration_years?: number; confidentiality_years?:number; planning_horizon_years?:number; criticality:string;hndl:string;review_priority:string;confidentiality_findings:string[]};
    records?: CanonicalRecord[]; scanner_version?: string; rules_version?: string; errors?: string[]; skipped_files?: number };
  provenance: { local_cache_hits?:Record<string,number>; platform_cache_hits?: number; snapshot_sha256?: string; analyzer_tree_sha256?: string; analyzer_git_head?: string; analyzer_worktree_dirty?: boolean; scope?: string; repository_url?: string; source_commit?: string; requested_ref?: string };
}
export interface ScanEvent { id: number; stage: string; files: number; findings: number; message: string; timestamp: string }
export interface Target { id: string; name: string; description: string }
export interface DashboardStats extends Coverage {
  totalScans: number; activeScans: number; totalFindings: number; unknownRoleCount: number;
  abstentionCount: number; recommendationCount: number;
  topPrimitives: { name: string; count: number }[]; roleDistribution: { name: string; count: number }[];
}
