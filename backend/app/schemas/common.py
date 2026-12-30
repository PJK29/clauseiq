"""Shared API types and constrained values."""

from enum import Enum
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ApiSchema(BaseModel):
    """Base for API models with predictable JSON-friendly enum values."""

    model_config = ConfigDict(use_enum_values=True)


class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ReviewStatus(str, Enum):
    NOT_REVIEWED = "not_reviewed"
    REQUIRED = "required"
    APPROVED = "approved"
    REJECTED = "rejected"
    EDITED = "edited"


class ConfidenceBand(str, Enum):
    HIGH = "high"
    REVIEW_REQUIRED = "review_required"
    MANUAL_ESCALATION = "manual_escalation"


class ConfidenceComponents(ApiSchema):
    """Consensus inputs, each normalized to the 0–100 scale."""

    detection_agreement: float = Field(..., ge=0, le=100, description="Agreement between available Groq and Gemini votes (D).")
    evidence_agreement: float = Field(..., ge=0, le=100, description="Agreement and source support for cited evidence (E).")
    rule_validation: float = Field(..., ge=0, le=100, description="Deterministic playbook validation result (R).")


class ConfidenceAssessment(ApiSchema):
    """Transparent heuristic confidence; this is not a legal probability."""

    score: float = Field(..., ge=0, le=100)
    band: ConfidenceBand
    components: ConfidenceComponents
    human_review_required: bool
    reasons: list[str] = Field(default_factory=list)


class ClauseEvidence(ApiSchema):
    """Source text supporting an extracted clause or finding."""

    text: str = Field(..., min_length=1, description="Verbatim text from the supplied contract.")
    section: Optional[str] = None
    page: Optional[int] = Field(default=None, ge=1)
    start_offset: Optional[int] = Field(default=None, ge=0)
    end_offset: Optional[int] = Field(default=None, ge=0)


class AgentFinding(ApiSchema):
    """One provider's normalized finding. HF semantic matches leave deviation unknown."""

    agent: str
    provider: str
    clause_id: UUID
    rule_id: str
    deviation_detected: Optional[bool] = None
    original_text: Optional[str] = None
    reason: Optional[str] = None
    risk_level: Optional[Severity] = None
    suggested_redline: Optional[str] = None
    self_assessed_confidence: Optional[float] = Field(default=None, ge=0, le=100)
    evidence: Optional[str] = None
    semantic_similarity: Optional[float] = Field(default=None, ge=0, le=100)


class ConsensusMetrics(ApiSchema):
    detection_agreement: float = Field(..., ge=0, le=100)
    evidence_agreement: float = Field(..., ge=0, le=100)
    rule_validation: float = Field(..., ge=0, le=100)
    rule_validation_status: str
    semantic_match: Optional[float] = Field(default=None, ge=0, le=100)
    severity_agreement: float = Field(..., ge=0, le=100)
    redline_agreement: float = Field(..., ge=0, le=100)
    detections: int = Field(..., ge=0)
    available_llm_agents: int = Field(..., ge=0)
    expected_llm_agents: int = Field(default=2, ge=1)
    detected_by: list[str] = Field(default_factory=list)
    consensus_label: str


class AgentAssessment(ApiSchema):
    """One agent's recorded assessment for the analysis workspace."""

    agent: str = Field(..., min_length=1)
    outcome: str = Field(..., min_length=1, description="Agent-specific outcome, such as agree, disagree, or uncertain.")
    summary: str
    confidence: Optional[float] = Field(default=None, ge=0, le=100)
    available: bool = True
    provider: Optional[str] = None
    model: Optional[str] = None
    finding_ids: list[UUID] = Field(default_factory=list)
    disagreement_notes: list[str] = Field(default_factory=list)
    findings: list[AgentFinding] = Field(default_factory=list)

