"""RAG: load documents -> chunk -> Gemini embeddings -> FAISS index -> semantic search."""
import json
import time
from pathlib import Path

import faiss
import numpy as np
from google.genai import types

import config

INDEX_FILE = config.INDEX_DIR / "index.faiss"
CHUNKS_FILE = config.INDEX_DIR / "chunks.json"


# ---------------------------------------------------------------- documents
def load_documents(kb_dir: Path = config.KB_DIR) -> list[dict]:
    """Each .txt file: header lines (TITLE/SOURCE/URL/TOPIC/UPDATED), blank line, then body text."""
    docs = []
    for path in sorted(Path(kb_dir).glob("*.txt")):
        raw = path.read_text(encoding="utf-8")
        head, _, body = raw.partition("\n\n")
        meta = {}
        for line in head.splitlines():
            key, _, val = line.partition(":")
            meta[key.strip().lower()] = val.strip()
        if body.strip():
            docs.append({"title": meta.get("title", path.stem), "source": meta.get("source", ""),
                         "url": meta.get("url", ""), "topic": meta.get("topic", ""),
                         "updated": meta.get("updated", ""), "file": path.name, "text": body.strip()})
    return docs


def chunk_text(text: str, size: int = 130, overlap: int = 25) -> list[str]:
    """Split into overlapping word windows so a sentence is not lost at a boundary."""
    words = text.split()
    if len(words) <= size:
        return [" ".join(words)] if words else []
    chunks, step = [], size - overlap
    for start in range(0, len(words), step):
        chunks.append(" ".join(words[start:start + size]))
        if start + size >= len(words):
            break
    return chunks


# ---------------------------------------------------------------- embeddings
def embed_texts(texts: list[str], task_type: str) -> np.ndarray:
    """Gemini embeddings, L2-normalised so inner product = cosine similarity."""
    client = config.get_client()
    vectors = []
    for i in range(0, len(texts), 50):
        batch = texts[i:i + 50]
        for attempt in range(3):
            try:
                resp = client.models.embed_content(
                    model=config.EMBEDDING_MODEL, contents=batch,
                    config=types.EmbedContentConfig(task_type=task_type, output_dimensionality=config.EMBED_DIM))
                vectors += [e.values for e in resp.embeddings]
                break
            except Exception:
                if attempt == 2:
                    raise
                time.sleep(5 * (attempt + 1))
    arr = np.array(vectors, dtype="float32")
    faiss.normalize_L2(arr)
    return arr


# ---------------------------------------------------------------- index
def build_index(embed=None) -> int:
    """Build and save the FAISS index. Returns the number of chunks."""
    embed = embed or embed_texts
    chunks = []
    for doc in load_documents():
        for piece in chunk_text(doc["text"]):
            chunks.append({**{k: doc[k] for k in ("title", "source", "url", "topic", "updated")}, "text": piece})
    if not chunks:
        raise ValueError("No documents found in knowledge_base/.")
    vectors = embed([c["text"] for c in chunks], "RETRIEVAL_DOCUMENT")
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    config.INDEX_DIR.mkdir(exist_ok=True)
    faiss.write_index(index, str(INDEX_FILE))
    CHUNKS_FILE.write_text(json.dumps(chunks, ensure_ascii=False), encoding="utf-8")
    return len(chunks)


def load_index():
    """Return (index, chunks) or None if the index has not been built yet."""
    if not (INDEX_FILE.exists() and CHUNKS_FILE.exists()):
        return None
    return faiss.read_index(str(INDEX_FILE)), json.loads(CHUNKS_FILE.read_text(encoding="utf-8"))


def search(query: str, k: int = config.TOP_K, threshold: float = config.SIMILARITY_THRESHOLD,
           loaded=None, embed=None) -> dict:
    """Returns {"hits": [chunks above threshold], "all": [top-k with scores]}.
    Empty "hits" means: no reliable evidence -> the chatbot must say it cannot answer."""
    loaded = loaded or load_index()
    if loaded is None:
        return {"hits": [], "all": []}
    index, chunks = loaded
    embed = embed or embed_texts
    q = embed([query], "RETRIEVAL_QUERY")
    scores, ids = index.search(q, min(k, len(chunks)))
    allr = [{**chunks[i], "score": float(s)} for s, i in zip(scores[0], ids[0]) if i >= 0]
    return {"hits": [r for r in allr if r["score"] >= threshold], "all": allr}
