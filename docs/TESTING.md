# Backend testing

From `backend/`, activate the project virtual environment and run:

```powershell
python -m pytest
```

Tests cover confidence thresholds and overrides, Groq/Gemini consensus, the Hugging Face matcher with a fake encoder, deterministic validation of the planted Northwind deviations, evidence anchoring, local JSON/CSV persistence, review decisions, upload endpoints, and mocked orchestration. The test suite does not call Gemini or Groq and does not load or download the real Hugging Face model.

To exercise the live model path, start the backend and submit the seeded sample through `/api/analyses`. That path uses the Gemini key from `backend/.env` and can incur provider usage.

For a repeatable real-provider run with a compact JSON report, from `backend/` run `python scripts/evaluate_northwind.py`. It calls the local FastAPI endpoint, stores the analysis, and reports provider availability, evidence, redlines, consensus, and confidence.
