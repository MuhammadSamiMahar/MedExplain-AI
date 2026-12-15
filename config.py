"""All settings and secrets live here. Other files do: import config"""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()  # reads .env when running locally

ROOT = Path(__file__).resolve().parent


def get_secret(name, default=None):
    """Environment/.env first, then Streamlit Secrets (used after deployment)."""
    value = os.getenv(name)
    if value:
        return value
    try:
        import streamlit as st
        return st.secrets.get(name, default)
    except Exception:
        return default


# ---- Gemini ----
GEMINI_API_KEY = get_secret("GEMINI_API_KEY")
GEMINI_MODEL = get_secret("GEMINI_MODEL", "gemini-2.5-flash")
EMBEDDING_MODEL = get_secret("EMBEDDING_MODEL", "gemini-embedding-001")
EMBED_DIM = 768

# ---- RAG ----
KB_DIR = ROOT / "knowledge_base"
INDEX_DIR = ROOT / "vector_db"
TOP_K = 4
# Placeholder: tune it using the scores shown in the app's "Debug" expander.
SIMILARITY_THRESHOLD = float(get_secret("SIMILARITY_THRESHOLD", 0.55))

# ---- App ----
LANGUAGES = ["Auto-detect", "English", "Urdu", "Roman Urdu", "Hindi", "Arabic"]
MAX_PDF_PAGES_OCR = 4

_client = None


def get_client():
    """Create the Gemini client once and reuse it."""
    global _client
    if _client is None:
        if not GEMINI_API_KEY:
            raise RuntimeError("GEMINI_API_KEY is not set.")
        from google import genai
        _client = genai.Client(api_key=GEMINI_API_KEY)
    return _client
