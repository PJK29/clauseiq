from pathlib import Path

from app.pipeline.rule_validation import validate_rule_clause
from app.services.clause_service import extract_clauses


SAMPLE = Path(__file__).resolve().parents[1] / "data" / "contracts" / "Northwind_Vendor_Services_Agreement.docx"


def test_planted_sample_deviations_are_deterministically_flagged():
    _, clauses = extract_clauses(SAMPLE)
    text_by_rule = {
        "liability_cap": next(item.text for item in clauses if "Limitation of Liability" in item.text),
        "termination_for_convenience": next(item.text for item in clauses if "Term and Termination" in item.text),
        "auto_renewal": next(item.text for item in clauses if "Term and Termination" in item.text),
        "data_ownership": next(item.text for item in clauses if "Data Ownership" in item.text),
        "indemnification": next(item.text for item in clauses if "Indemnification" in item.text),
        "payment_terms": next(item.text for item in clauses if "Fees and Payment" in item.text),
        "governing_law": next(item.text for item in clauses if "Governing Law" in item.text),
    }
    for rule_id, clause_text in text_by_rule.items():
        result = validate_rule_clause(rule_id, clause_text)
        assert result.status == "violation", f"{rule_id}: {result.reason}"

