# Backend testing

From `backend/`, activate the project virtual environment and run:

```powershell
python -m pytest
```

Tests cover confidence thresholds and overrides, the supplied Northwind contract's clause extraction and seven rule mappings, evidence anchoring, local JSON/CSV persistence, review decisions, upload endpoints, and a mocked analysis orchestration path. The test suite does not call Gemini.

To exercise the live model path, start the backend and submit the seeded sample through `/api/analyses`. That path uses the Gemini key from `backend/.env` and can incur provider usage.
