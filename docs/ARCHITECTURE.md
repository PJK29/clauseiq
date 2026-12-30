# ClauseIQ backend architecture

The backend is a local FastAPI service. It accepts DOCX, PDF, TXT, and Markdown contracts, extracts clause text with character offsets, maps clauses to the seven-rule playbook, and coordinates a small review pipeline.

## Analysis flow

1. `document_parser.py` extracts ordered paragraphs, table rows, and PDF page text.
2. `clause_service.py` turns each section into an `ExtractedClause` with exact source evidence.
3. `playbook_matcher.py` maps likely clause topics to rules with visible cue phrases.
4. Gemini and Groq independently analyze the same clauses and complete playbook, returning one shared Pydantic schema with deviations, evidence, severity, self-assessment, and redlines.
5. The local Hugging Face MiniLM model identifies semantically relevant clause/rule pairs. It is an embedding matcher, not a deviation-voting legal reviewer.
6. `consensus.py` compares detections, evidence passages, severities, and redlines. `rule_validation.py` checks the seven rule conditions deterministically.
7. `validator.py` verifies that a proposed redline's original text appears in cited contract text. `confidence.py` calculates `0.4D + 0.3E + 0.3R` and applies human-review overrides.
8. `storage.py` saves analysis JSON and history/review CSV files under `backend/data/results/`.

Clause extraction, cue matching, semantic retrieval, rule checks, and provenance checks run locally. Gemini and Groq each make one independent analysis call. Hugging Face output is retained as a semantic signal; missing output is marked unavailable and is not treated as a negative vote.

## API surface

Routes are defined in `backend/app/api/routes.py` and mounted under `/api`. The FastAPI schema is available at `/docs`. The seeded Northwind sample appears in `GET /api/contracts` and can be analyzed using its returned `id`.

## Local persistence

Uploaded contracts are stored under `backend/data/contracts/uploads/`. Analysis JSON, a contract index, history CSV, and review CSV are stored under `backend/data/results/`. These prototype files are local; there is no database or login flow.
