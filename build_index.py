"""Build the FAISS index from knowledge_base/ (needs GEMINI_API_KEY). Run: python build_index.py
Commit the generated vector_db/ folder to GitHub so the deployed app does not need to rebuild it."""
import rag

print(f"Index built with {rag.build_index()} chunks.")
