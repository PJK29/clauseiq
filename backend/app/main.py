"""FastAPI application entry point for ClauseIQ."""

from fastapi import FastAPI


app = FastAPI(
    title="ClauseIQ API",
    description="Contract review and redlining API.",
    version="0.1.0",
)


@app.get("/health", tags=["system"])
def health_check() -> dict[str, str]:
    """Report that the API process is responding."""
    return {"status": "ok"}
