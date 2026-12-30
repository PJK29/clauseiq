"""Runtime configuration loaded from backend/.env or the process environment."""

import os
from pathlib import Path

from dotenv import load_dotenv


BACKEND_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(BACKEND_ROOT / ".env", override=False)


class LLMConfigurationError(RuntimeError):
    """Raised when an LLM operation is requested without provider settings."""


def get_llm_settings() -> tuple[str, str]:
    """Return Gemini model and key without exposing credentials in logs or responses."""
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("Gemini_API_Key")
    if not api_key:
        raise LLMConfigurationError("Gemini API key is not configured in backend/.env.")
    model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
    return model, api_key


def get_groq_settings() -> tuple[str, str]:
    """Return Groq model and key; a missing key leaves that agent unavailable."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise LLMConfigurationError("Groq API key is not configured in backend/.env.")
    model = os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b")
    return model, api_key
