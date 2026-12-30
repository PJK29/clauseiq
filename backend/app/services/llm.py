"""Gemini-backed LangChain model creation."""

from langchain_google_genai import ChatGoogleGenerativeAI

from ..config import get_llm_settings


def get_chat_model() -> ChatGoogleGenerativeAI:
    model, api_key = get_llm_settings()
    return ChatGoogleGenerativeAI(
        model=model,
        google_api_key=api_key,
        temperature=0,
        max_retries=1,
    )
