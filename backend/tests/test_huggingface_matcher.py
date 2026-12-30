from uuid import uuid4

from app.agents.huggingface_matcher import find_semantic_rule_matches
from app.schemas import ExtractedClause


class SameVectorEncoder:
    def encode(self, texts, normalize_embeddings=True):
        return [[1.0, 0.0] for _ in texts]


def test_huggingface_embedding_output_is_semantic_signal_not_deviation_vote():
    clauses = [ExtractedClause(title="Payment", text="Customer pays invoices within fifteen days.")]
    playbook = {"rules": [{"id": "payment_terms", "title": "Payment terms", "requirement": "Net 30 or longer."}]}
    matches = find_semantic_rule_matches(clauses, playbook, encoder=SameVectorEncoder())
    assert len(matches) == 1
    assert matches[0].deviation_detected is None
    assert matches[0].semantic_similarity == 100
    assert "does not assess compliance" in matches[0].reason
