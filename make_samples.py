"""Creates 3 synthetic lab reports (fake data) in samples/. Run once: python make_samples.py"""
from pathlib import Path

import pymupdf
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

OUT = Path("samples")
OUT.mkdir(exist_ok=True)
styles = getSampleStyleSheet()

REPORTS = {
    "cbc_report.pdf": ("Complete Blood Count (CBC)", [
        ("Hemoglobin", "10.5", "g/dL", "12.0 - 16.0"),
        ("WBC Count", "7.2", "x10^3/uL", "4.0 - 11.0"),
        ("Platelet Count", "265", "x10^3/uL", "150 - 450"),
        ("Hematocrit", "34.1", "%", "36.0 - 46.0"),
        ("MCV", "82", "fL", "80 - 100"),
    ]),
    "lipid_sugar_report.pdf": ("Lipid Profile and Blood Sugar", [
        ("Total Cholesterol", "228", "mg/dL", "< 200"),
        ("HDL Cholesterol", "52", "mg/dL", "> 40"),
        ("LDL Cholesterol", "151", "mg/dL", "< 100"),
        ("Triglycerides", "140", "mg/dL", "< 150"),
        ("Fasting Blood Sugar", "112", "mg/dL", "70 - 100"),
    ]),
    "liver_function_report.pdf": ("Liver Function Test (LFT)", [
        ("ALT (SGPT)", "28", "U/L", "7 - 56"),
        ("AST (SGOT)", "31", "U/L", "10 - 40"),
        ("Total Bilirubin", "0.8", "mg/dL", "0.1 - 1.2"),
        ("Albumin", "3.2", "g/dL", "3.5 - 5.0"),
        ("Alkaline Phosphatase", "95", "U/L", "44 - 147"),
    ]),
}

for filename, (title, rows) in REPORTS.items():
    doc = SimpleDocTemplate(str(OUT / filename), pagesize=A4)
    story = [
        Paragraph("Sample Diagnostic Laboratory (SYNTHETIC - FAKE DATA)", styles["Title"]),
        Paragraph("Patient: Test Patient &nbsp;&nbsp; Age/Sex: 30 / F &nbsp;&nbsp; Date: 01-12-2026", styles["Normal"]),
        Spacer(1, 12),
        Paragraph(title, styles["Heading2"]),
    ]
    table = Table([["Test", "Result", "Unit", "Reference Range"]] + [list(r) for r in rows],
                  colWidths=[170, 70, 90, 120])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    story.append(table)
    doc.build(story)

# Image-only PDF (simulates a scanned report): render page to an image, put the image in a new PDF
src = pymupdf.open(OUT / "cbc_report.pdf")
pix = src[0].get_pixmap(dpi=150)
scan = pymupdf.open()
page = scan.new_page(width=src[0].rect.width, height=src[0].rect.height)
page.insert_image(page.rect, pixmap=pix)
scan.save(OUT / "scanned_cbc_report.pdf")

print("Created:", sorted(p.name for p in OUT.glob("*.pdf")))
