# ClauseIQ backend architecture

The backend is a local FastAPI service. It accepts DOCX, PDF, TXT, and Markdown contracts, extracts clause text with character offsets, maps clauses to the seven-rule playbook, and coordinates a small review pipeline.

## Analysis flow

1. `document_parser.py` extracts ordered paragraphs, table rows, and PDF page text.
2. `clause_service.py` turns each section into an `ExtractedClause` with exact source evidence.
3. `playbook_matcher.py` maps likely clause topics to rules with visible cue phrases. It identifies candidates; it does not decide compliance.
4. The LangChain Gemini analyst checks the candidate clauses and returns deviations with redline proposals in a Pydantic output shape.
5. `validator.py` checks evidence presence and verifies that a proposed redline's original text appears in cited contract text.
6. The independent Gemini reviewer assesses evidence, rule fit, and redline support in a second call.
7. `confidence.py` computes the weighted heuristic and applies human-review flags.
8. `storage.py` saves analysis JSON and history/review CSV files under `backend/data/results/`.

Clause extraction and cue matching are deterministic. The analyst and independent reviewer are model calls. Redline formatting and provenance checks are local code. The pipeline makes at most two model calls per analysis.

## API surface

Routes are defined in `backend/app/api/routes.py` and mounted under `/api`. The FastAPI schema is available at `/docs`. The seeded Northwind sample appears in `GET /api/contracts` and can be analyzed using its returned `id`.

## Local persistence

Uploaded contracts are stored under `backend/data/contracts/uploads/`. Analysis JSON, a contract index, history CSV, and review CSV are stored under `backend/data/results/`. These prototype files are local; there is no database or login flow.
