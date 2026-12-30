"""Transparent rule-specific checks for the seven local playbook rules."""

from dataclasses import dataclass
import re


NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40,
    "sixty": 60, "ninety": 90,
}


@dataclass(frozen=True)
class RuleValidationResult:
    status: str
    reason: str


def _duration(text: str, unit: str) -> int | None:
    word_pattern = "|".join(re.escape(word) for word in NUMBER_WORDS)
    pattern = rf"\b(?P<word>\d{{1,3}}|{word_pattern})(?:\s*\(\s*(?P<numeric>\d{{1,3}})\s*\))?\s+{unit}\b"
    match = re.search(pattern, text.casefold())
    if not match:
        return None
    if match.group("numeric"):
        return int(match.group("numeric"))
    value = match.group("word")
    return int(value) if value.isdigit() else NUMBER_WORDS[value]


def validate_rule_clause(rule_id: str, clause_text: str) -> RuleValidationResult:
    """Return a transparent violation/compliant/uncertain result for a clause."""
    text = re.sub(r"\s+", " ", clause_text).casefold()
    if rule_id == "liability_cap":
        months = _duration(text, "months?")
        if months is None:
            return RuleValidationResult("uncertain", "No liability cap period was parsed deterministically.")
        if months == 12:
            return RuleValidationResult("compliant", "The stated liability cap period is 12 months.")
        return RuleValidationResult("violation", f"The stated liability cap period is {months} months, not 12 months.")

    if rule_id == "termination_for_convenience":
        if "convenience" not in text or "terminat" not in text:
            return RuleValidationResult("uncertain", "No termination-for-convenience language was identified.")
        termination_text = text.split("terminate for convenience", 1)[-1]
        days = _duration(termination_text, "days?")
        if days is None:
            return RuleValidationResult("uncertain", "The termination notice period could not be parsed.")
        if days >= 30:
            return RuleValidationResult("compliant", f"The notice period is {days} days.")
        return RuleValidationResult("violation", f"The notice period is {days} days, below 30 days.")

    if rule_id == "auto_renewal":
        if not any(term in text for term in ("renew", "auto-renew")):
            return RuleValidationResult("uncertain", "No auto-renewal language was identified.")
        days = _duration(text, "days?")
        penalty_free = any(term in text for term in ("penalty-free", "without penalty", "no penalty"))
        if days is not None and days < 30:
            return RuleValidationResult("violation", f"The renewal notice period is {days} days, below 30 days.")
        if not penalty_free:
            return RuleValidationResult("violation", "Penalty-free cancellation is not stated.")
        if days is None:
            return RuleValidationResult("uncertain", "The renewal notice period could not be parsed.")
        return RuleValidationResult("compliant", "The notice is at least 30 days and cancellation is penalty-free.")

    if rule_id == "data_ownership":
        vendor_owns = re.search(r"(?:owned|ownership) by (?:the )?vendor", text) or ("owned by vendor" in text)
        customer_owns = re.search(r"(?:owned|ownership) by (?:zycus|customer)", text)
        if vendor_owns:
            return RuleValidationResult("violation", "The clause assigns data ownership to the vendor.")
        if customer_owns:
            return RuleValidationResult("compliant", "The clause assigns data ownership to Zycus or the customer.")
        return RuleValidationResult("uncertain", "Ownership language needs reviewer interpretation.")

    if rule_id == "indemnification":
        customer_indemnifies = "customer shall indemnify" in text
        vendor_indemnifies = "vendor shall indemnify" in text
        if customer_indemnifies and vendor_indemnifies:
            return RuleValidationResult("compliant", "Both parties have indemnification language.")
        one_sided_vendor_phrase = "no indemnification obligations" in text and ("vendor" in text or "customer" in text)
        if customer_indemnifies or vendor_indemnifies or one_sided_vendor_phrase or ("indemnify" in text and "customer" in text and "vendor" in text):
            return RuleValidationResult("violation", "The indemnification language appears one-sided.")
        return RuleValidationResult("uncertain", "Mutual indemnification could not be confirmed deterministically.")

    if rule_id == "payment_terms":
        days = _duration(text, "days?")
        if days is None:
            return RuleValidationResult("uncertain", "The payment period could not be parsed.")
        if days >= 30:
            return RuleValidationResult("compliant", f"The payment period is {days} days.")
        return RuleValidationResult("violation", f"The payment period is {days} days, below Net 30.")

    if rule_id == "governing_law":
        if "vendor's headquarters" in text or "vendor’s headquarters" in text or "vendor's home" in text:
            return RuleValidationResult("violation", "The clause selects the vendor's home jurisdiction.")
        if "zycus" in text or "neutral jurisdiction" in text:
            return RuleValidationResult("compliant", "The clause names Zycus or a neutral jurisdiction.")
        return RuleValidationResult("uncertain", "Jurisdiction favourability is not mapped deterministically.")

    return RuleValidationResult("uncertain", "The rule has no deterministic validator.")


def validation_score(result: RuleValidationResult, deviation_detected: bool = True) -> float:
    if result.status == "uncertain":
        return 50.0
    agrees = (result.status == "violation") == deviation_detected
    return 100.0 if agrees else 0.0
