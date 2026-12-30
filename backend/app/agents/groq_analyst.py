"""Groq contract analyst using the same structured response contract as Gemini."""

from typing import Sequence

from ..schemas import ClauseRuleMatch, ExtractedClause
from ..services.llm import get_groq_chat_model
from .analyst import analyze_playbook
from .types import AnalystOutput


def analyze_with_groq(
    clauses: Sequence[ExtractedClause],
    rule_matches: Sequence[ClauseRuleMatch],
    playbook: dict,
    *,
    model=None,
) -> AnalystOutput:
    groq_model = model or get_groq_chat_model()
    model_name = getattr(groq_model, "model_name", "")
    structured_method = "json_mode" if model_name in {
        "openai/gpt-oss-20b",
        "openai/gpt-oss-120b",
    } else "function_calling"
    return analyze_playbook(
        clauses,
        rule_matches,
        playbook,
        model=groq_model,
        structured_method=structured_method,
        strict=None,
    )
