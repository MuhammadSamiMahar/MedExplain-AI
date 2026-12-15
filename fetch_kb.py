"""Downloads MedlinePlus health-topic summaries into knowledge_base/ (run on YOUR computer).

Uses the official MedlinePlus Web Service (NLM). Please keep the source name and URL
(they are saved in every file and shown as citations in the app).
Run: python fetch_kb.py          Then rebuild the index from the app's Sources tab.
Edit TOPICS to add or remove topics. Check each printed title looks right.
"""
import html
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

TOPICS = ["Anemia", "Hemoglobin test", "Complete blood count", "White blood cell disorders",
          "Platelet disorders", "Cholesterol", "Triglycerides", "Diabetes", "Type 1 diabetes",
          "Type 2 diabetes", "Blood glucose", "High blood pressure", "Liver function tests",
          "Fatty liver disease", "Vitamin D", "Migraine", "Thyroid tests", "Kidney tests",
          "Iron deficiency anemia", "Vitamin B12"]

API = "https://wsearch.nlm.nih.gov/ws/query?db=healthTopics&retmax=1&term="
OUT = Path("knowledge_base")
OUT.mkdir(exist_ok=True)


def clean(raw: str) -> str:
    text = re.sub(r"<[^>]+>", " ", raw or "")
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


for term in TOPICS:
    try:
        with urllib.request.urlopen(API + urllib.parse.quote(term), timeout=20) as resp:
            root = ET.fromstring(resp.read())
        doc = root.find(".//document")
        if doc is None:
            print(f"[no result] {term}")
            continue
        fields = {c.get("name"): c.text for c in doc.findall("content")}
        title, summary = clean(fields.get("title")), clean(fields.get("FullSummary"))
        if len(summary) < 100:
            print(f"[too short] {term}")
            continue
        fname = "medlineplus_" + re.sub(r"[^a-z0-9]+", "_", term.lower()).strip("_") + ".txt"
        (OUT / fname).write_text(
            f"TITLE: {title}\nSOURCE: MedlinePlus (U.S. National Library of Medicine)\n"
            f"URL: {doc.get('url')}\nTOPIC: {term}\nUPDATED: {date.today().isoformat()} (retrieved)\n\n{summary}\n",
            encoding="utf-8")
        print(f"[saved] {term} -> {title}")
    except Exception as exc:
        print(f"[error] {term}: {type(exc).__name__}")
