# ClauseIQ

AI contract review prototype built around a Zycus playbook, clause evidence, proposed redlines, confidence scoring, and human review.

## Backend

The backend parses DOCX, PDF, TXT, and Markdown contracts. It maps clauses to the seven local playbook rules, asks Gemini for a deviation and redline assessment, asks an independent reviewer to check it, then stores JSON and CSV results under `backend/data/results/`.

### Run locally on Windows

From the repository root in PowerShell:

```powershell
cd backend
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API is at `http://127.0.0.1:8000`; interactive API docs are at `http://127.0.0.1:8000/docs`.

The backend reads `Gemini_API_Key` from `backend/.env` (or `GEMINI_API_KEY`) and defaults to `gemini-3.8-flash`. Keep the real key in `backend/.env`; `.env.example` documents the model setting without a key.

### Run backend tests

With the backend virtual environment active, from `backend/`:

```powershell
python -m pytest
```

The test suite uses local fixtures and mocked agent responses; it does not call Gemini.

### Main endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/health` | API process status |
| GET, POST | `/api/contracts` | List supplied sample and upload contracts |
| GET | `/api/playbook` | Read the seven local playbook rules |
| POST | `/api/analyses` | Analyze a stored contract by `contract_id` |
| GET | `/api/analyses` | List saved analyses |
| GET | `/api/analyses/{analysis_id}` | Read an analysis and agent assessments |
| POST | `/api/analyses/{analysis_id}/findings/{finding_id}/review` | Approve, reject, or edit a proposed redline |
| GET | `/api/history.csv`, `/api/reviews.csv` | Download history and reviewer decisions |
| GET | `/api/diagnostics` | Check Gemini configuration without exposing the key |

Analysis confidence is a transparent heuristic, not a probability. All findings require human approval. Evidence and rule matching are deterministic; the independent reviewer can flag disagreement or unsupported redlines for escalation.
