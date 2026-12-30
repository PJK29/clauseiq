"""FastAPI application entry point for ClauseIQ."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.routes import router


app = FastAPI(
    title="ClauseIQ API",
    description="Contract review and redlining API.",
    version="0.1.0",
)
app.include_router(router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://clauseiq-five.vercel.app",
    ],
    allow_origin_regex=r"^https://clauseiq-(?:[a-z0-9]+|git-[a-z0-9-]+)-pjk-29-s-projects\.vercel\.app$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["system"])
def health_check() -> dict[str, str]:
    """Report that the API process is responding."""
    return {"status": "ok"}
