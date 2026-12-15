"""Report reading: file -> text -> table of test values -> status vs. the lab's own reference range.

Safety rule: values, units and ranges are NEVER invented. Every value comes from the text of the
report, and anything the AI extracts is rejected unless it literally appears in that text.
"""
import json
import re

import pandas as pd
import pymupdf
from google.genai import types

import config

MIN_CHARS_PER_PAGE = 50
ROW_TOLERANCE = 3.0
COLUMNS = ["Test", "Value", "Unit", "Reference Range"]

NUM = r"\d+(?:\.\d+)?"
ROW_RE = re.compile(
    rf"^(?P<test>[A-Za-z][A-Za-z0-9 ()/%.,'\-]*?)\s+(?P<value>{NUM})\s+"
    rf"(?P<unit>\S*[A-Za-z%/]\S*)\s+"
    rf"(?P<range>[<>]=?\s*{NUM}|{NUM}\s*[-–]\s*{NUM})\s*$"
)


# ---------------------------------------------------------------- PDF / image -> text
def _page_to_lines(page) -> list[str]:
    """Rebuild lines from word positions so a table row stays on one line."""
    words = page.get_text("words")
    items = sorted(((w[1] + w[3]) / 2, w[0], w[4]) for w in words)
    rows, current, current_y = [], [], None
    for y, x, word in items:
        if current_y is None or abs(y - current_y) <= ROW_TOLERANCE:
            current.append((x, word))
            current_y = y if current_y is None else (current_y + y) / 2
        else:
            rows.append(current)
            current, current_y = [(x, word)], y
    if current:
        rows.append(current)
    return [" ".join(word for _, word in sorted(row)) for row in rows]


def extract_pdf_text(file_bytes: bytes) -> dict:
    """Returns {"text", "pages", "is_scanned"}. is_scanned=True means no usable text layer."""
    try:
        doc = pymupdf.open(stream=file_bytes, filetype="pdf")
    except Exception as exc:
        raise ValueError("Could not open this file as a PDF.") from exc
    with doc:
        page_lines = [_page_to_lines(page) for page in doc]
    text = "\n".join("\n".join(lines) for lines in page_lines).strip()
    avg_chars = len(text) / max(len(page_lines), 1)
    return {"text": text, "pages": len(page_lines), "is_scanned": avg_chars < MIN_CHARS_PER_PAGE}


OCR_PROMPT = (
    "Transcribe all text in this medical report image exactly as written. Put each table row on one "
    "line, with the columns separated by single spaces (test name, result, unit, reference range). "
    "Do not correct, translate, summarize or add anything. If a part is unreadable, skip it."
)


def ocr_image_with_gemini(image_bytes: bytes, mime_type: str = "image/png") -> str:
    client = config.get_client()
    part = types.Part.from_bytes(data=image_bytes, mime_type=mime_type)
    resp = client.models.generate_content(model=config.GEMINI_MODEL, contents=[OCR_PROMPT, part])
    return (resp.text or "").strip()


def pdf_pages_to_png(file_bytes: bytes, max_pages: int) -> list[bytes]:
    with pymupdf.open(stream=file_bytes, filetype="pdf") as doc:
        return [page.get_pixmap(dpi=150).tobytes("png") for page in list(doc)[:max_pages]]


def read_report(filename: str, file_bytes: bytes) -> dict:
    """Return {"text": str, "method": str}. Uses the PDF text layer when present, Gemini vision otherwise."""
    name = filename.lower()
    if name.endswith(".pdf"):
        result = extract_pdf_text(file_bytes)
        if not result["is_scanned"]:
            return {"text": result["text"], "method": "PDF text layer (PyMuPDF)"}
        pages = pdf_pages_to_png(file_bytes, config.MAX_PDF_PAGES_OCR)
        text = "\n".join(ocr_image_with_gemini(p, "image/png") for p in pages)
        return {"text": text.strip(), "method": "Scanned PDF read with Gemini vision"}
    if name.endswith((".jpg", ".jpeg")):
        return {"text": ocr_image_with_gemini(file_bytes, "image/jpeg"), "method": "Image read with Gemini vision"}
    if name.endswith(".png"):
        return {"text": ocr_image_with_gemini(file_bytes, "image/png"), "method": "Image read with Gemini vision"}
    raise ValueError("Unsupported file type. Please upload a PDF, JPG, JPEG or PNG.")


# ---------------------------------------------------------------- text -> rows
def extract_values_regex(text: str) -> list[dict]:
    rows = []
    for line in text.splitlines():
        m = ROW_RE.match(line.strip())
        if m:
            rows.append({"Test": m["test"].strip(), "Value": m["value"], "Unit": m["unit"],
                         "Reference Range": re.sub(r"\s+", " ", m["range"]).strip()})
    return rows


def extract_values_gemini(text: str) -> list[dict]:
    """Fallback for unusual layouts. Anything not literally present in `text` is rejected."""
    prompt = (
        "From this lab report text, list every test result. Return JSON: "
        '[{"test": str, "value": str, "unit": str or "", "range": str or ""}]. '
        "Copy value, unit and range EXACTLY as written. Use \"\" if the unit or range is not written. "
        "Never guess or calculate anything.\n\nREPORT TEXT:\n" + text[:12000]
    )
    client = config.get_client()
    resp = client.models.generate_content(
        model=config.GEMINI_MODEL, contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0))
    try:
        items = json.loads(resp.text)
    except (json.JSONDecodeError, TypeError):
        return []
    rows = []
    for it in items if isinstance(items, list) else []:
        if not isinstance(it, dict):
            continue
        test, value = str(it.get("test", "")).strip(), str(it.get("value", "")).strip()
        unit, rng = str(it.get("unit", "")).strip(), str(it.get("range", "")).strip()
        if not test or not value or value not in text or test not in text:
            continue                     # value/test not in the report -> reject
        if unit and unit not in text:
            unit = ""
        if rng and rng not in text:
            rng = ""
        rows.append({"Test": test, "Value": value, "Unit": unit, "Reference Range": rng})
    return rows


def extract_values(text: str) -> tuple[list[dict], str]:
    """Rules first (fast, exact); Gemini only if the rules found fewer than 2 rows."""
    rows = extract_values_regex(text)
    if len(rows) >= 2:
        return rows, "rule-based parser"
    try:
        return extract_values_gemini(text), "AI extraction (values verified against the text)"
    except Exception:
        return rows, "rule-based parser (AI fallback unavailable)"


# ---------------------------------------------------------------- range comparison
def parse_range(text: str):
    """'12.0 - 16.0' / '< 200' / '> 40'  ->  dict with low/high and inclusivity, or None."""
    if not text:
        return None
    t = text.replace("–", "-").strip()
    m = re.fullmatch(rf"({NUM})\s*-\s*({NUM})", t)
    if m:
        return {"low": float(m[1]), "high": float(m[2]), "low_incl": True, "high_incl": True}
    m = re.fullmatch(rf"(<=?|>=?)\s*({NUM})", t)
    if m:
        op, num = m[1], float(m[2])
        if op.startswith("<"):
            return {"low": None, "high": num, "low_incl": True, "high_incl": op == "<="}
        return {"low": num, "high": None, "low_incl": op == ">=", "high_incl": True}
    return None


BELOW, WITHIN, ABOVE, UNKNOWN = ("Below range", "Within range", "Above range", "Unable to determine")


def classify(value, range_text: str) -> str:
    try:
        v = float(str(value).strip())
    except ValueError:
        return UNKNOWN
    r = parse_range(str(range_text))
    if r is None:
        return UNKNOWN
    if r["low"] is not None and (v < r["low"] or (v == r["low"] and not r["low_incl"])):
        return BELOW
    if r["high"] is not None and (v > r["high"] or (v == r["high"] and not r["high_incl"])):
        return ABOVE
    return WITHIN


def build_table(rows: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(rows, columns=COLUMNS)
    df["Status"] = [classify(v, r) for v, r in zip(df["Value"], df["Reference Range"])]
    return df
