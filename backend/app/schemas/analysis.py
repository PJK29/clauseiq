"""Request and response models for contract analysis."""

from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from pydantic import Field

from .common import (
    AgentAssessment,
    ApiSchema,
    ClauseEvidence,
    ConsensusMetrics,
    ConfidenceAssessment,
    ReviewStatus,
    Severity,
)


class AnalysisRequest(ApiSchema):
    """Start analysis for a contract already stored by the upload API."""

    contract_id: UUID
    playbook_id: str = Field(default="zycus_standard", min_length=1)


class ExtractedClause(ApiSchema):
    id: UUID = Field(default_factory=uuid4)
    title: Optional[str] = None
    text: str = Field(..., min_length=1)
    evidence: list[ClauseEvidence] = Field(default_factory=list)


class ClauseRuleMatch(ApiSchema):
    clause_id: UUID
    rule_id: str = Field(..., min_length=1)
    matched_terms: list[str] = Field(default_factory=list)


class Redline(ApiSchema):
    original_text: str = Field(..., min_length=1)
    proposed_text: str = Field(..., min_length=1)
    explanation: str = Field(..., min_length=1)


class Finding(ApiSchema):
    id: UUID = Field(default_factory=uuid4)
    rule_id: str = Field(..., min_length=1)
    title: str = Field(..., min_length=1)
    severity: Severity
    deviation: str = Field(..., min_length=1)
    evidence: list[ClauseEvidence] = Field(default_factory=list)
    redline: Optional[Redline] = None
    confidence: ConfidenceAssessment
    consensus: Optional[ConsensusMetrics] = None
    review_status: ReviewStatus = ReviewStatus.NOT_REVIEWED
    flags: list[str] = Field(default_factory=list, description="Examples: missing_evidence, agent_disagreement, unsupported_redline.")


class AnalysisResult(ApiSchema):
    id: UUID = Field(default_factory=uuid4)
    contract_id: UUID
    contract_name: str
    playbook_id: str
    status: str = Field(..., description="For example: completed, needs_review, or failed.")
    created_at: datetime
    completed_at: Optional[datetime] = None
    clauses: list[ExtractedClause] = Field(default_factory=list)
    rule_matches: list[ClauseRuleMatch] = Field(default_factory=list)
    findings: list[Finding] = Field(default_factory=list)
    agents: list[AgentAssessment] = Field(default_factory=list)
    overall_confidence: Optional[ConfidenceAssessment] = None
    warnings: list[str] = Field(default_factory=list)


class AnalysisListResponse(ApiSchema):
    items: list[AnalysisResult] = Field(default_factory=list)
    total: int = Field(..., ge=0)

