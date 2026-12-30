# Confidence and uncertainty

ClauseIQ uses a transparent heuristic, not a calibrated probability that a legal conclusion is correct:

`C = 0.4D + 0.3E + 0.3R`

- `D`: Groq/Gemini detection agreement. A missing provider reduces available corroboration; it is not a negative vote.
- `E`: evidence support and agreement between provider-cited passages.
- `R`: deterministic validation that the contract wording conflicts with the structured rule.

Each component is normalized to 0–100. Scores of 85–100 are high-confidence suggestions, 65–84 require review, and scores below 65 are escalated for manual review. The embedding similarity from Hugging Face is displayed separately and does not count as a deviation vote.

Every finding still requires human approval. Missing evidence, provider disagreement, critical deviations, or unsupported redlines add review reasons regardless of score. A redline whose original text cannot be found in cited evidence is removed from the accepted recommendation. The traceability check does not prove that replacement language is legally appropriate; that remains subject to reviewer judgment.
