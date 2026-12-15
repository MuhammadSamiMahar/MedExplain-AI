"""Run: python check.py  -> verifies packages and the Gemini API key."""
import importlib
import sys

MODULES = {"streamlit": "streamlit", "pymupdf": "pymupdf", "google.genai": "google-genai",
           "faiss": "faiss-cpu", "numpy": "numpy", "pandas": "pandas",
           "dotenv": "python-dotenv", "pytest": "pytest"}

ok = True
print(f"Python {sys.version.split()[0]}")
for module, pip_name in MODULES.items():
    try:
        importlib.import_module(module)
        print(f"[OK]      {pip_name}")
    except Exception as exc:
        ok = False
        print(f"[MISSING] {pip_name} -> pip install {pip_name} ({type(exc).__name__})")

import config

if not config.GEMINI_API_KEY:
    ok = False
    print("[MISSING] GEMINI_API_KEY (add it to the .env file)")
else:
    from google import genai
    client = genai.Client(api_key=config.GEMINI_API_KEY)
    try:
        r = client.models.generate_content(model=config.GEMINI_MODEL, contents="Reply with the single word: OK")
        print(f"[OK]      Gemini text ({config.GEMINI_MODEL}): {r.text.strip()[:30]}")
    except Exception as exc:
        ok = False
        print(f"[FAILED]  Gemini text: {type(exc).__name__}: {str(exc)[:150]}")
    try:
        e = client.models.embed_content(model=config.EMBEDDING_MODEL, contents="hemoglobin")
        print(f"[OK]      Gemini embeddings ({config.EMBEDDING_MODEL}): vector size {len(e.embeddings[0].values)}")
    except Exception as exc:
        ok = False
        print(f"[FAILED]  Gemini embeddings: {type(exc).__name__}: {str(exc)[:150]}")

print("\nAll checks passed." if ok else "\nSome checks failed. Fix the items above and run again.")
