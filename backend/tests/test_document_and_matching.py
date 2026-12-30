from pathlib import Path

from app.services.clause_service import extract_clauses
from app.services.playbook_matcher import match_clause_to_rules


SAMPLE = Path(__file__).resolve().parents[1] / "data" / "contracts" / "Northwind_Vendor_Services_Agreement.docx"


def test_sample_contract_extracts_source_text_and_offsets():
    parsed, clauses = extract_clauses(SAMPLE)
    assert "Northwind Vendor Solutions" in parsed.text
    assert "Vendor Services Agreement" in parsed.text
    assert "What your agent should catch" not in parsed.text
    assert len(clauses) >= 8
    assert all(clause.evidence and clause.evidence[0].text == clause.text for clause in clauses)
    assert all(parsed.text[section.start_offset:section.end_offset] == section.text for section in parsed.sections)


def test_sample_maps_to_all_seven_playbook_rules():
    _, clauses = extract_clauses(SAMPLE)
    matches = match_clause_to_rules(clauses)
    assert {match.rule_id for match in matches} == {
        "liability_cap",
        "termination_for_convenience",
        "auto_renewal",
        "data_ownership",
        "indemnification",
        "payment_terms",
        "governing_law",
    }

