"""Redline construction from analyst proposals."""

from ..schemas import Redline
from .types import FindingProposal


def build_redline(proposal: FindingProposal) -> Redline | None:
    """Convert a non-empty analyst proposal into the public redline schema."""
    original = proposal.redline_original_text.strip()
    proposed = proposal.proposed_text.strip()
    if not original or not proposed:
        return None
    return Redline(
        original_text=original,
        proposed_text=proposed,
        explanation=proposal.rationale.strip() or proposal.deviation.strip(),
    )
