# ClauseIQ

ClauseIQ reviews vendor contracts against a Zycus playbook. It highlights deviations, quotes the source clause, proposes replacement language, and keeps model disagreement visible for human review.

## What it does

- Checks seven playbook areas: liability, termination, auto-renewal, data ownership, indemnification, payment, and governing law.
- Runs independent Gemini and Groq contract reviews.
- Uses a local MiniLM embedding model to find semantically relevant clauses. MiniLM is a retrieval signal, not a third legal opinion.
- Validates findings with deterministic playbook checks and reports detection, evidence, and redline differences.
- Lets reviewers approve, edit, or reject recommendations.
- Saves analyses and review history locally under `backend/data/results`.

All findings require human review. Consensus scores are heuristics, not probabilities that a legal conclusion is correct.

## Requirements

- Python 3.11 or later
- Node.js and npm
- Gemini and Groq API keys for both independent model reviews

## Configure the backend

From the repository root, create the virtual environment and install backend packages:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item ..\.env.example .env
```

Add your provider settings to `backend/.env`:

```dotenv
GEMINI_API_KEY=your-gemini-key
GEMINI_MODEL=gemini-3.8-flash
GROQ_API_KEY=your-groq-key
GROQ_MODEL=openai/gpt-oss-120b
```

Keep real API keys in `.env`; do not commit them.

## Run the app

Start the backend in one terminal:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

Start the frontend in another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite. The API documentation is available at `http://127.0.0.1:8000/docs` while the backend is running.

## Verify the backend

From `backend/`, run the automated tests:

```powershell
python -m pytest
```

For a live Northwind sample analysis, run:

```powershell
python scripts/evaluate_northwind.py
```

The evaluator calls Gemini and Groq and may incur provider usage. It also loads the local MiniLM model.

## Provider troubleshooting

An analysis is saved even when a provider fails. The workspace warnings describe that saved run; they do not update retroactively after a configuration or code change. Start a new analysis to get new provider results.

When Groq fails, check the backend terminal for the provider exception. The diagnostics page confirms whether the key is configured, but a configured key does not guarantee that the selected model accepted the request.

## Project layout

```text
backend/    FastAPI API, agents, analysis pipeline, rules, storage, and tests
frontend/   React and TypeScript review workspace
```

ClauseIQ is a prototype for contract review support, not legal advice.
