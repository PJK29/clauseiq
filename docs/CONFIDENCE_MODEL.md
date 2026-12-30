# Confidence and uncertainty

ClauseIQ uses a transparent heuristic, not a calibrated probability that a legal conclusion is correct:

`C = 0.35E + 0.25P + 0.25V + 0.15A`

- `E`: supporting evidence quality
- `P`: playbook matching strength
- `V`: independent reviewer agreement
- `A`: extraction quality

Each component is normalized to 0–100. Scores of 85–100 are high-confidence suggestions, 65–84 require review, and scores below 65 are escalated for manual review.

Every finding still requires human approval. Missing evidence, reviewer disagreement, critical deviations, or unsupported redlines add review reasons regardless of score. A redline whose original text cannot be found in cited evidence is removed from the accepted recommendation. The traceability check does not prove that replacement language is legally appropriate; that remains subject to reviewer judgment.
