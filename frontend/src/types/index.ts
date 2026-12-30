export type Severity = 'low' | 'medium' | 'high' | 'critical'
export type ConfidenceBand = 'high' | 'review_required' | 'manual_escalation'
export type ReviewStatus = 'not_reviewed' | 'required' | 'approved' | 'rejected' | 'edited'

export interface ContractRecord {
  id: string
  filename: string
  uploaded_at: string
  is_sample: boolean
}

export interface ClauseEvidence {
  text: string
  section?: string | null
  page?: number | null
  start_offset?: number | null
  end_offset?: number | null
}

export interface ConfidenceAssessment {
  score: number
  band: ConfidenceBand
  human_review_required: boolean
  reasons: string[]
  components: {
    detection_agreement: number
    evidence_agreement: number
    rule_validation: number
  }
}

export interface ConsensusMetrics {
  detection_agreement: number
  evidence_agreement: number
  rule_validation: number
  rule_validation_status: 'violation' | 'compliant' | 'uncertain' | string
  semantic_match?: number | null
  severity_agreement: number
  redline_agreement: number
  detections: number
  available_llm_agents: number
  expected_llm_agents: number
  detected_by: string[]
  consensus_label: string
}

export interface Redline {
  original_text: string
  proposed_text: string
  explanation: string
}

export interface Finding {
  id: string
  rule_id: string
  title: string
  severity: Severity
  deviation: string
  evidence: ClauseEvidence[]
  redline?: Redline | null
  confidence: ConfidenceAssessment
  consensus?: ConsensusMetrics | null
  review_status: ReviewStatus
  flags: string[]
}

export interface AgentFinding {
  agent: string
  provider: string
  clause_id: string
  rule_id: string
  deviation_detected?: boolean | null
  original_text?: string | null
  reason?: string | null
  risk_level?: Severity | null
  suggested_redline?: string | null
  self_assessed_confidence?: number | null
  evidence?: string | null
  semantic_similarity?: number | null
}

export interface AgentAssessment {
  agent: string
  outcome: string
  summary: string
  confidence?: number | null
  available: boolean
  provider?: string | null
  model?: string | null
  finding_ids: string[]
  disagreement_notes: string[]
  findings: AgentFinding[]
}

export interface AnalysisResult {
  id: string
  contract_id: string
  contract_name: string
  playbook_id: string
  status: string
  created_at: string
  completed_at?: string | null
  clauses: Array<{ id: string; title?: string | null; text: string; evidence: ClauseEvidence[] }>
  findings: Finding[]
  agents: AgentAssessment[]
  overall_confidence?: ConfidenceAssessment | null
  warnings: string[]
}

export interface AnalysisListResponse {
  items: AnalysisResult[]
  total: number
}

export interface ContractListResponse {
  items: ContractRecord[]
  total: number
}

export interface PlaybookRule {
  id: string
  title: string
  requirement: string
  severity: Severity
  evaluation_guidance: string
}

export interface Playbook {
  id: string
  name: string
  version: string
  description: string
  rules: PlaybookRule[]
}

export interface Diagnostics {
  gemini_model?: string | null
  gemini_configured: boolean
  groq_model?: string | null
  groq_configured: boolean
  huggingface_provider: string
  huggingface_model: string
  persistence: string
}
