"""Contract upload and listing models."""

from datetime import datetime
from uuid import UUID

from .common import ApiSchema


class ContractRecord(ApiSchema):
    id: UUID
    filename: str
    uploaded_at: datetime
    is_sample: bool = False


class ContractListResponse(ApiSchema):
    items: list[ContractRecord]
    total: int
