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
    """Heuristic inputs, each normalized to the 0–100 scale."""

    evidence: float = Field(..., ge=0, le=100, description="Evidence quality (E).")
    playbook_match: float = Field(..., ge=0, le=100, description="Playbook matching strength (P).")
    reviewer_agreement: float = Field(..., ge=0, le=100, description="Independent reviewer agreement (V).")
    extraction_quality: float = Field(..., ge=0, le=100, description="Extraction quality (A).")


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


class AgentAssessment(ApiSchema):
    """One agent's recorded assessment for the analysis workspace."""

    agent: str = Field(..., min_length=1)
    outcome: str = Field(..., min_length=1, description="Agent-specific outcome, such as agree, disagree, or uncertain.")
    summary: str
    confidence: Optional[float] = Field(default=None, ge=0, le=100)
    finding_ids: list[UUID] = Field(default_factory=list)
    disagreement_notes: list[str] = Field(default_factory=list)

