"""MedExplain AI - Streamlit app (UI only; the logic lives in report.py, rag.py, chat.py)."""
import pandas as pd
import streamlit as st

import chat
import config
import rag
import report

st.set_page_config(page_title="MedExplain AI", page_icon="🩺", layout="wide")

st.markdown("""
<style>
.hero {background: linear-gradient(135deg,#0f766e 0%,#0e7490 100%); padding: 1.6rem 2rem;
       border-radius: 14px; color: white; margin-bottom: 1rem;}
.hero h1 {margin: 0; font-size: 2rem; color: white;}
.hero p {margin: .3rem 0 0 0; opacity: .92;}
.card {border: 1px solid rgba(128,128,128,.3); border-radius: 12px; padding: 1rem 1.2rem; margin-bottom: .8rem;}
.src {font-size: .85rem; opacity: .85;}
</style>
""", unsafe_allow_html=True)

# ------------------------------------------------------------------ session state
for key, default in {"messages": [], "raw_table": None, "confirmed": None, "explanation": None,
                     "report_text": "", "report_name": "", "extract_info": ""}.items():
    st.session_state.setdefault(key, default)


@st.cache_resource(show_spinner=False)
def get_index():
    """Load the FAISS index. If it does not exist yet (e.g. first run on Streamlit Cloud), build it once."""
    loaded = rag.load_index()
    if loaded is None and config.GEMINI_API_KEY and rag.load_documents():
        try:
            rag.build_index()
            loaded = rag.load_index()
        except Exception:
            loaded = None  # the Sources tab shows a manual "Build index" button
    return loaded


STATUS_COLORS = {report.BELOW: "background-color: #fde68a; color: #111",
                 report.ABOVE: "background-color: #fecaca; color: #111",
                 report.WITHIN: "background-color: #bbf7d0; color: #111",
                 report.UNKNOWN: "background-color: #e5e7eb; color: #111"}


def style_status(df: pd.DataFrame):
    return df.style.map(lambda v: STATUS_COLORS.get(v, ""), subset=["Status"])


def show_sources(sources: list[dict]):
    if not sources:
        return
    with st.expander(f"📚 Sources ({len(sources)})"):
        for i, s in enumerate(sources, 1):
            link = f" - [{s['url']}]({s['url']})" if s.get("url") else ""
            st.markdown(f"<div class='src'>[{i}] <b>{s['title']}</b> - {s['source']}{link} "
                        f"<i>(updated {s.get('updated') or 'n/a'})</i></div>", unsafe_allow_html=True)


# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.header("⚙️ Settings")
    language = st.selectbox("Answer language", config.LANGUAGES, index=0,
                            help="Auto-detect answers in the language you write in (English, Urdu, Roman Urdu...).")
    if config.GEMINI_API_KEY:
        st.success("Gemini API key found")
    else:
        st.error("GEMINI_API_KEY missing. Add it to .env (local) or Streamlit Secrets (cloud).")
    idx = get_index()
    st.info(f"Knowledge index: {len(idx[1])} chunks" if idx else "Knowledge index not built yet (see the Sources tab).")
    if st.button("🗑️ Delete my session data", width="stretch"):
        for k in ["messages", "raw_table", "confirmed", "explanation", "report_text", "report_name", "extract_info"]:
            st.session_state.pop(k, None)
        st.rerun()
    st.caption("Nothing is stored on a server: your report and chat live only in this browser session.")

st.markdown("""<div class="hero"><h1>🩺 MedExplain AI</h1>
<p>Understand your medical reports and health questions in simple language, with sources.</p></div>""",
            unsafe_allow_html=True)
st.warning("**Educational information only.** MedExplain AI is not a doctor and does not diagnose, prescribe or "
           "replace professional care. In an emergency, contact your local emergency service immediately.")

tab_home, tab_report, tab_chat, tab_sources, tab_about = st.tabs(
    ["🏠 Home", "📄 Report Analyzer", "💬 Health Assistant", "📚 Knowledge & Sources", "🛡️ About & Safety"])

# ------------------------------------------------------------------ home
with tab_home:
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("<div class='card'><h3>📄 Report Analyzer</h3>Upload a lab report (PDF, JPG, PNG). "
                    "Review the extracted values, then see which are below, within or above the lab's own "
                    "reference ranges, with a plain-language explanation.</div>", unsafe_allow_html=True)
    with c2:
        st.markdown("<div class='card'><h3>💬 Health Assistant</h3>Ask about your report or general health topics "
                    "in English, Urdu or Roman Urdu. Answers come from a medical knowledge base with citations. "
                    "If no reliable source is found, it says so.</div>", unsafe_allow_html=True)
    st.markdown("**How it works:** Upload → Review & correct values → Analyze → Ask follow-up questions.")
    st.caption("Supported answer languages: " + ", ".join(config.LANGUAGES[1:]) +
               ". Quality is best in English; always double-check important information with a doctor.")

# ------------------------------------------------------------------ report analyzer
with tab_report:
    st.subheader("1. Upload your report")
    st.caption("Tip: only upload de-identified or sample reports in a demo. Scanned files are read by the Gemini API.")
    up = st.file_uploader("PDF, JPG, JPEG or PNG", type=["pdf", "jpg", "jpeg", "png"])

    if up is not None and st.button("Extract values", type="primary"):
        try:
            with st.spinner("Reading the report..."):
                data = up.getvalue()
                result = report.read_report(up.name, data)
                rows, how = report.extract_values(result["text"])
            st.session_state.report_text = result["text"]
            st.session_state.report_name = up.name
            st.session_state.extract_info = f"{result['method']}; values found by {how}"
            st.session_state.raw_table = pd.DataFrame(rows, columns=report.COLUMNS)
            st.session_state.confirmed, st.session_state.explanation = None, None
        except ValueError as exc:
            st.error(str(exc))
        except Exception as exc:
            st.error("Could not read this report. If it is a scan or image, check the Gemini API key and try again.")

    if st.session_state.raw_table is not None:
        st.caption(f"File: {st.session_state.report_name} - {st.session_state.extract_info}")
        if up is not None and up.type and up.type.startswith("image"):
            st.image(up, caption="Uploaded file", width=360)
        with st.expander("Extracted text"):
            st.text(st.session_state.report_text or "(no text found)")

        st.subheader("2. Review and correct the extracted values")
        if st.session_state.raw_table.empty:
            st.info("No test values were detected. You can add rows manually below.")
        edited = st.data_editor(st.session_state.raw_table, num_rows="dynamic", width="stretch",
                                key="editor", hide_index=True)

        if st.button("✅ Confirm and analyze", type="primary"):
            table = edited.fillna("").astype(str)
            table = table[table["Test"].str.strip() != ""].reset_index(drop=True)
            st.session_state.confirmed = report.build_table(table.to_dict("records"))
            st.session_state.explanation = None
            if len(st.session_state.confirmed):
                try:
                    with st.spinner("Writing a plain-language explanation..."):
                        st.session_state.explanation = chat.explain_report(
                            st.session_state.confirmed, language, get_index())
                except chat.LLMError as exc:
                    st.warning(f"Values were compared, but the explanation could not be generated: {exc}")

    if st.session_state.confirmed is not None and len(st.session_state.confirmed):
        df = st.session_state.confirmed
        st.subheader("3. Result")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Within range", int((df["Status"] == report.WITHIN).sum()))
        m2.metric("Below range", int((df["Status"] == report.BELOW).sum()))
        m3.metric("Above range", int((df["Status"] == report.ABOVE).sum()))
        m4.metric("Unable to determine", int((df["Status"] == report.UNKNOWN).sum()))
        st.dataframe(style_status(df), width="stretch", hide_index=True)
        st.caption("Status compares each value only with the reference range printed on your report. "
                   "It is not a diagnosis.")
        if st.session_state.explanation:
            st.markdown("### Explanation")
            st.markdown(st.session_state.explanation["text"])
            show_sources(st.session_state.explanation["sources"])
        st.info("Go to the **💬 Health Assistant** tab and choose *About my report* to ask follow-up questions.")

# ------------------------------------------------------------------ chat
with tab_chat:
    has_report = st.session_state.confirmed is not None and len(st.session_state.confirmed) > 0
    mode_label = st.radio("Chat mode", ["General health", "About my report"], horizontal=True,
                          help="'About my report' needs a confirmed report from the Report Analyzer tab.")
    mode = "report" if mode_label == "About my report" else "general"
    if mode == "report" and not has_report:
        st.info("No confirmed report yet. Upload and confirm a report first, or switch to General health.")

    col_a, col_b = st.columns([6, 1])
    with col_b:
        if st.button("Clear chat"):
            st.session_state.messages = []
            st.rerun()

    for m in st.session_state.messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
            show_sources(m.get("sources", []))

    question = st.chat_input("Ask a health question (English / اردو / Roman Urdu)...")
    if question:
        question = question[:1000]
        st.session_state.messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            try:
                with st.spinner("Searching sources..."):
                    res = chat.answer_question(
                        question, st.session_state.messages[:-1], mode,
                        st.session_state.confirmed if has_report else None, language, get_index())
                st.markdown(res["answer"])
                show_sources(res["sources"])
                with st.expander("🔧 Debug (for testing)"):
                    st.write({"detected language": res["language"], **res["debug"],
                              "threshold": config.SIMILARITY_THRESHOLD})
                st.session_state.messages.append(
                    {"role": "assistant", "content": res["answer"], "sources": res["sources"]})
            except chat.LLMError as exc:
                st.error(str(exc))
        st.caption(chat.DISCLAIMER)

# ------------------------------------------------------------------ sources
with tab_sources:
    st.subheader("Knowledge base")
    docs = rag.load_documents()
    if docs:
        st.dataframe(pd.DataFrame([{"Title": d["title"], "Topic": d["topic"], "Source": d["source"],
                                    "URL": d["url"] or "-", "Updated": d["updated"]} for d in docs]),
                     width="stretch", hide_index=True)
    else:
        st.warning("knowledge_base/ is empty. Run `python make_starter_kb.py` and `python fetch_kb.py`.")
    st.caption("Documents marked 'Starter notes' are short general-education notes written for this project. "
               "Run fetch_kb.py to add official MedlinePlus documents with real URLs.")
    st.markdown("**Search index** (FAISS + Gemini embeddings)")
    if st.button("🔨 Build / rebuild index", disabled=not docs):
        try:
            with st.spinner("Embedding documents..."):
                n = rag.build_index()
            get_index.clear()
            st.success(f"Index built with {n} chunks.")
            st.rerun()
        except Exception as exc:
            st.error(f"Could not build the index: {type(exc).__name__}. Check the Gemini API key and rate limits.")

# ------------------------------------------------------------------ about
with tab_about:
    st.subheader("Safety policy")
    st.markdown("""
- **No diagnosis, no prescriptions, no dose advice.** Answers that look like these are blocked.
- **No invented data.** Values, units and ranges come only from your report; anything the AI extracts must appear in the report text.
- **Evidence first.** Answers use retrieved sources; if none are reliable the assistant says it cannot answer.
- **You stay in control.** You review and correct extracted values before any analysis.
- **Emergency words** (e.g. chest pain, trouble breathing, self-harm) trigger an urgent-care message instead of an answer.
- **Prompt-injection protection** and a topic check keep the assistant on health information.
""")
    st.subheader("Privacy")
    st.markdown("""
- No database: your report and chat are kept only in your browser session and disappear when you close the tab or press *Delete my session data*.
- Report text and questions are sent to the Google Gemini API to produce answers. Use only sample or de-identified reports in demos.
""")
    st.subheader("Limitations")
    st.markdown("""
- Value extraction can fail on unusual report layouts; always review the table.
- Urdu and Roman Urdu quality depends on the language model and has not been clinically validated.
- The starter knowledge base is small; add MedlinePlus documents for wider coverage.
- This is a student project for education, not a medical device.
""")
