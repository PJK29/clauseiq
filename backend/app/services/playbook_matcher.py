"""Transparent deterministic mapping from extracted clauses to playbook rules."""

import json
import re
from pathlib import Path
from typing import Iterable, Optional

from ..schemas import ClauseRuleMatch, ExtractedClause


DEFAULT_PLAYBOOK_PATH = Path(__file__).resolve().parents[2] / "data" / "playbooks" / "zycus_playbook.json"

# These terms identify the subject of a clause; they do not decide whether it complies.
RULE_CUES: dict[str, tuple[str, ...]] = {
    "liability_cap": ("liability", "limitation of liability", "cap", "consequential damages"),
    "termination_for_convenience": ("termination for convenience", "terminate for convenience", "written notice"),
    "auto_renewal": ("auto-renew", "automatically renewing", "renewal", "non-renewal"),
    "data_ownership": ("data ownership", "data", "insights", "derivative works"),
    "indemnification": ("indemnification", "indemnify", "hold harmless"),
    "payment_terms": ("payment", "invoice", "net 30", "days of receipt"),
    "governing_law": ("governing law", "jurisdiction", "courts located"),
}


def load_playbook(path: Optional[str | Path] = None) -> dict:
    """Load the local playbook JSON used by the deterministic matcher."""
    playbook_path = Path(path) if path is not None else DEFAULT_PLAYBOOK_PATH
    with playbook_path.open("r", encoding="utf-8") as playbook_file:
        playbook = json.load(playbook_file)
    if not isinstance(playbook.get("rules"), list):
        raise ValueError("Playbook JSON must contain a rules array.")
    return playbook


def match_clause_to_rules(
    clauses: Iterable[ExtractedClause],
    playbook_path: Optional[str | Path] = None,
) -> list[ClauseRuleMatch]:
    """Return rule candidates with matched cue phrases for each clause.

    This function only identifies relevant rules. It does not decide compliance,
    severity, or whether a redline is legally appropriate.
    """
    playbook = load_playbook(playbook_path)
    known_rule_ids = {rule.get("id") for rule in playbook["rules"] if rule.get("id")}
    results: list[ClauseRuleMatch] = []

    for clause in clauses:
        searchable = f"{clause.title or ''}\n{clause.text}".casefold()
        for rule_id, cues in RULE_CUES.items():
            if rule_id not in known_rule_ids:
                continue
            matched_terms = [cue for cue in cues if re.search(re.escape(cue), searchable, flags=re.IGNORECASE)]
            if matched_terms:
                results.append(ClauseRuleMatch(clause_id=clause.id, rule_id=rule_id, matched_terms=matched_terms))

    return results
