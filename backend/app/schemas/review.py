"""Human review request and response models."""

from datetime import datetime
from typing import Literal, Optional
from uuid import UUID, uuid4

from pydantic import Field

from .common import ApiSchema, ReviewStatus


class ReviewRequest(ApiSchema):
    decision: Literal["approve", "reject", "edit"]
    edited_redline: Optional[str] = Field(default=None, min_length=1)
    note: Optional[str] = None


class ReviewRecord(ApiSchema):
    id: UUID = Field(default_factory=uuid4)
    analysis_id: UUID
    finding_id: UUID
    decision: str
    status: ReviewStatus
    edited_redline: Optional[str] = None
    note: Optional[str] = None
    reviewed_at: datetime

