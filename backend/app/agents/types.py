"""Structured model outputs used by the AI review agents."""

from typing import Literal

from pydantic import BaseModel, Field


class FindingProposal(BaseModel):
    clause_index: int = Field(ge=0)
    rule_id: str
    title: str
    severity: Literal["low", "medium", "high", "critical"]
    deviation: str
    rationale: str
    redline_original_text: str
    proposed_text: str
    confidence: float = Field(default=50, ge=0, le=100)


class AnalystOutput(BaseModel):
    findings: list[FindingProposal] = Field(default_factory=list)
    summary: str


class ReviewerCheck(BaseModel):
    finding_index: int = Field(ge=0)
    agrees: bool
    evidence_supported: bool
    rule_match_supported: bool
    redline_supported: bool
    rationale: str


class ReviewerOutput(BaseModel):
    checks: list[ReviewerCheck] = Field(default_factory=list)
