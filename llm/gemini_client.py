import os

from dotenv import load_dotenv
from google import genai

DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"


def get_gemini_model() -> str:
    """Return the configured Gemini model name from environment variables."""
    load_dotenv()
    model = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip()
    return model or DEFAULT_GEMINI_MODEL


def get_gemini_client() -> genai.Client:
    """Initialize and return a Google Gen AI SDK client."""
    load_dotenv()
    api_key = (
        os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or ""
    ).strip()
    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY is not set. Add it to your .env file before using the AI SQL Assistant."
        )
    return genai.Client(api_key=api_key)
