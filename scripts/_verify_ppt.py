"""
Full verification of MedGemma_Prescription_Review.pptx.
Checks: slide count, required keywords per slide, no out-of-bounds shapes.
"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from pptx import Presentation
from pptx.util import Emu

prs = Presentation("docs/MedGemma_Prescription_Review.pptx")
SW, SH = prs.slide_width, prs.slide_height

EXPECTED = [
    # (slide_title_keywords, must_contain_keywords)
    (["MedGemma Prescription Review"], ["prototype", "Clinical Tool"]),
    (["Agenda"], ["Problem Statement", "Azure"]),
    (["Problem Statement"], ["manual", "auditability", "OCR"]),
    (["What We Built"], ["Ingest", "Store", "Export"]),
    (["Key Features"], ["OCR", "Persistence", "Export"]),
    (["System Architecture"], ["ingestion.py", "store.py", "ui/app.py"]),
    (["Data Flow"], ["PrescriptionRecord", "ReviewStore"]),
    (["OCR Pipeline"], ["Tesseract", "Otsu", "PSM"]),
    (["Tech Stack"], ["Pydantic", "Streamlit", "pytesseract", "sqlite3"]),
    (["Extraction Schema"], ["PrescriptionExtraction", "MedicationItem", "RunMetadata"]),
    (["Inference Providers"], ["MockMedGemmaProvider", "GoogleGemmaProvider", "ABC"]),
    (["Reviewer UI"], ["Approve", "Reject", "Filter"]),
    (["Sample Results"], ["handwritten", "parse_success", "tests passing"]),
    (["Limitations"], ["clinical tool", "handwriting", "PHI"]),
    (["Azure"], ["Blob", "Document Intelligence", "Cosmos"]),
    (["Thank You"], ["streamlit run", "Not a clinical tool"]),
]

PASS = True
total_issues = 0

print(f"Slides: {len(prs.slides)}  (expected 16)")
if len(prs.slides) != 16:
    print("  FAIL: wrong slide count")
    PASS = False
print()

for idx, (slide, (title_kw, body_kw)) in enumerate(zip(prs.slides, EXPECTED), 1):
    # Collect all text
    all_text = []
    for shape in slide.shapes:
        if shape.has_text_frame:
            for para in shape.text_frame.paragraphs:
                all_text.append(para.text)
    full = "\n".join(all_text)

    issues = []

    # Check title keywords
    if not any(kw.lower() in full.lower() for kw in title_kw):
        issues.append(f"Missing title keyword: {title_kw}")

    # Check body keywords
    for kw in body_kw:
        if kw.lower() not in full.lower():
            issues.append(f"Missing keyword: '{kw}'")

    # Check out-of-bounds
    for shape in slide.shapes:
        if shape.left is None:
            continue
        r = shape.left + shape.width
        b = shape.top + shape.height
        if r > SW + Emu(50000):
            issues.append(f"shape_id={shape.shape_id} right={r/914400:.2f}\" overflows slide")
        if b > SH + Emu(50000):
            issues.append(f"shape_id={shape.shape_id} bottom={b/914400:.2f}\" overflows slide")

    status = "PASS" if not issues else "FAIL"
    if issues:
        PASS = False
        total_issues += len(issues)
    print(f"Slide {idx:02d}  {status}  ({len(slide.shapes)} shapes)")
    for iss in issues:
        print(f"       !! {iss}")

print()
print(f"{'ALL CHECKS PASSED' if PASS else f'ISSUES FOUND: {total_issues}'}")
print(f"File size: {Presentation.__module__}")  # just to confirm pptx loaded
