"""Local Hugging Face semantic rule matching (not a legal-opinion agent)."""

import os
from typing import Sequence

from ..schemas import AgentFinding, ExtractedClause


MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
_encoder = None


def _load_encoder():
    global _encoder
    if _encoder is None:
        from sentence_transformers import SentenceTransformer

        model_name = os.getenv("HF_EMBEDDING_MODEL", MODEL_NAME)
        _encoder = SentenceTransformer(model_name, device="cpu")
    return _encoder


def _similarity(left, right) -> float:
    left_values = [float(value) for value in left]
    right_values = [float(value) for value in right]
    dot = sum(a * b for a, b in zip(left_values, right_values))
    left_norm = sum(value * value for value in left_values) ** 0.5
    right_norm = sum(value * value for value in right_values) ** 0.5
    if not left_norm or not right_norm:
        return 0.0
    return dot / (left_norm * right_norm)


def find_semantic_rule_matches(
    clauses: Sequence[ExtractedClause],
    playbook: dict,
    *,
    encoder=None,
    threshold: float = 0.30,
) -> list[AgentFinding]:
    """Return semantically relevant clause/rule pairs with no deviation vote.

    Similarity is a retrieval signal. It does not tell whether wording complies
    with a rule and must never be presented as an independent legal conclusion.
    """
    if not clauses:
        return []
    encoder = encoder or _load_encoder()
    rules = playbook["rules"]
    rule_queries = [f"{rule['title']}: {rule['requirement']}" for rule in rules]
    clause_texts = [f"{clause.title or ''}\n{clause.text}" for clause in clauses]
    vectors = encoder.encode(rule_queries + clause_texts, normalize_embeddings=True)
    rule_vectors = vectors[:len(rule_queries)]
    clause_vectors = vectors[len(rule_queries):]
    results: list[AgentFinding] = []

    for rule, rule_vector in zip(rules, rule_vectors):
        for clause, clause_vector in zip(clauses, clause_vectors):
            similarity = _similarity(rule_vector, clause_vector)
            if similarity < threshold:
                continue
            results.append(AgentFinding(
                agent="huggingface_semantic_matcher",
                provider="Hugging Face",
                clause_id=clause.id,
                rule_id=rule["id"],
                deviation_detected=None,
                original_text=clause.text,
                reason="Semantic relevance candidate only; this embedding model does not assess compliance.",
                evidence=clause.text,
                semantic_similarity=round(max(0.0, min(1.0, similarity)) * 100, 2),
            ))
    return results
