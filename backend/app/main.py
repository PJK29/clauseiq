"""FastAPI application entry point for ClauseIQ."""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.routes import router


app = FastAPI(
    title="ClauseIQ API",
    description="Contract review and redlining API.",
    version="0.1.0",
)
app.include_router(router)
default_frontend_origins = ",".join((
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "https://clauseiq-five.vercel.app",
    "https://clauseiq-ogevmhjj7-pjk-29-s-projects.vercel.app",
))
configured_frontend_origins = os.getenv("FRONTEND_ORIGINS", "").strip() or default_frontend_origins
frontend_origins = [
    origin.strip().rstrip("/")
    for origin in configured_frontend_origins.split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=frontend_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["system"])
def health_check() -> dict[str, str]:
    """Report that the API process is responding."""
    return {"status": "ok"}
