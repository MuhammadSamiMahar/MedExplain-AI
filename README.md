# 🩺 MedExplain AI

A medical-report analyzer and health-information assistant. Upload a lab report, review the extracted
values, see which are below / within / above the lab's own reference ranges, and ask follow-up questions.
Answers are grounded in a medical knowledge base (RAG) with source citations.

> **Educational tool only.** Not a doctor. It never diagnoses, prescribes or advises on medicine doses.

## Features
- **Report Analyzer:** PDF (text or scanned), JPG, PNG → test, value, unit, reference range → status.
  The user reviews and corrects the table before analysis. Nothing is invented: AI-extracted values are
  rejected unless they appear in the report text.
- **Health Assistant:** general health questions or questions about the uploaded report, with chat memory,
  answer-language selection (English, Urdu, Roman Urdu, Hindi, Arabic), and source citations.
- **RAG:** documents → chunks → Gemini embeddings → FAISS → similarity threshold → grounded answer.
  If no source passes the threshold, the bot says it cannot answer and does **not** call the LLM.
- **Safety:** emergency detection (multi-language), prompt-injection guard, topic check, answer validator
  (blocks diagnosis / dosage language, flags numbers not found in the sources), disclaimers.
- **Privacy:** no database; data lives only in the browser session ("Delete my session data" button).

## Architecture
```
Upload ─► report.py ─► text ─► rule parser (fallback: Gemini, verified) ─► editable table ─► status vs. range
                                                                                     │ confirmed values
Question ─► safety (emergency / injection) ─► Gemini: language + English query ─► rag.py (FAISS)
        ─► evidence? no ─► fixed "cannot verify" message
                    yes ─► Gemini answer (sources + report only) ─► validator ─► answer + citations
```
Files: `app.py` (UI) · `report.py` (extraction + comparison) · `rag.py` (retrieval) · `chat.py` (safety + answers)
· `config.py` · `fetch_kb.py` / `make_starter_kb.py` (knowledge base) · `tests/`.

## Run locally (Windows PowerShell)
```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env        # then put your Gemini key in .env
python check.py               # verifies packages + Gemini key
python make_starter_kb.py     # starter knowledge base (14 notes)
python fetch_kb.py            # optional: official MedlinePlus documents (needs internet)
python build_index.py         # builds vector_db/ (uses the Gemini embeddings API)
streamlit run app.py
```
Sample (fake) reports are in `samples/`. Regenerate with `python make_samples.py`.

## Tests
```powershell
python -m pytest -q
```
Tests cover PDF extraction, value parsing, range comparison, chunking and retrieval (fake embeddings),
safety rules, the chat pipeline (mocked Gemini) and UI rendering. They do **not** call the real Gemini API.

## Deploy on Streamlit Community Cloud
1. Push to GitHub (`.env` is git-ignored; **commit `vector_db/`** after building the index).
2. share.streamlit.io → New app → select repo, branch, main file `app.py`.
3. Advanced settings → Secrets: paste the contents of `.streamlit/secrets.toml.example` with your real key.
4. Deploy, then test: upload a sample report, ask a question, try an emergency phrase.

## Limitations
- Extraction can fail on unusual layouts; always review the table.
- Retrieval threshold (`SIMILARITY_THRESHOLD`) is a starting value - tune it using the Debug expander.
- Urdu / Roman Urdu quality depends on Gemini and is not clinically validated.
- Starter knowledge base is small; use `fetch_kb.py` to add MedlinePlus documents.
- Gemini free tier has rate limits; scanned reports and the first index build use API calls.
