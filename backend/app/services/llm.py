"""Gemini-backed LangChain model creation."""

from ..config import get_groq_settings, get_llm_settings


def get_chat_model():
    from langchain_google_genai import ChatGoogleGenerativeAI

    model, api_key = get_llm_settings()
    return ChatGoogleGenerativeAI(
        model=model,
        google_api_key=api_key,
        temperature=0,
        max_retries=1,
    )


def get_groq_chat_model():
    from langchain_groq import ChatGroq

    model, api_key = get_groq_settings()
    return ChatGroq(
        model=model,
        api_key=api_key,
        temperature=0,
        max_retries=1,
    )
