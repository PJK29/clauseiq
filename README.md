# ClauseIQ
https://clauseiq-five.vercel.app/


AI contract review prototype built around a Zycus playbook, clause evidence, proposed redlines, confidence scoring, and human review.

## Backend

The backend parses DOCX, PDF, TXT, and Markdown contracts. It maps clauses to the seven local playbook rules, gets independent deviation and redline proposals from Gemini and Groq, compares them with a local Hugging Face semantic matcher, validates evidence and rules deterministically, then stores JSON and CSV results under `backend/data/results/`.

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

The backend reads `Gemini_API_Key` (or `GEMINI_API_KEY`) and `GROQ_API_KEY` from `backend/.env`. Gemini defaults to `gemini-3.8-flash`; Groq defaults to `qwen/qwen3.8-27b`. The first semantic analysis may download `sentence-transformers/all-MiniLM-L6-v2` locally. Keep provider keys in `backend/.env`; `.env.example` contains names and model defaults only.

### Run backend tests

With the backend virtual environment active, from `backend/`:

```powershell
python -m pytest
```

The test suite uses local fixtures and mocked agent responses; it does not call Gemini or Groq and does not download the Hugging Face model.

## Frontend

The React + TypeScript Vite shell is in `frontend/`. Vite 8 needs Node.js 20.19+ or 22.12+.

```powershell
cd frontend
npm i
npm run dev
```

The frontend runs at `http://127.0.0.1:5173` and proxies `/api` requests to the backend at `http://127.0.0.1:8000`. Start the backend in a separate terminal first.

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
| GET | `/api/diagnostics` | Check provider configuration without exposing keys |

Analysis confidence uses `0.4D + 0.3E + 0.3R`: detection agreement between Groq and Gemini, evidence agreement, and deterministic rule validation. Hugging Face semantic similarity is shown as retrieval evidence; it is not a legal vote. All findings require human approval.
