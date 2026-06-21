"""
Generate a comprehensive Word document for the MedGemma Prescription Review project.
Output: docs/MedGemma_Prescription_Review.docx
"""
from __future__ import annotations
from pathlib import Path
from docx import Document
from docx.shared import Pt, RGBColor, Inches, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import copy

OUT_PATH = Path("docs/MedGemma_Prescription_Review.docx")

# ── Colour constants ───────────────────────────────────────────────────────────
NAVY   = RGBColor(0x00, 0x2B, 0x5C)
TEAL   = RGBColor(0x00, 0x87, 0x8A)
WHITE  = RGBColor(0xFF, 0xFF, 0xFF)
LGRAY  = RGBColor(0xF4, 0xF4, 0xF4)
DGRAY  = RGBColor(0x2D, 0x2D, 0x2D)
MGRAY  = RGBColor(0x55, 0x55, 0x55)
GREEN  = RGBColor(0x1A, 0x7A, 0x4A)
AMBER  = RGBColor(0xD4, 0x7A, 0x00)
RED    = RGBColor(0xB3, 0x1B, 0x1B)


# ── Low-level XML helpers ──────────────────────────────────────────────────────

def set_cell_bg(cell, hex_color: str):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def set_cell_borders(cell, size: int = 4, color: str = "BBBBBB"):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcBorders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(size))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        tcBorders.append(el)
    tcPr.append(tcBorders)


def set_row_height(row, height_cm: float):
    tr = row._tr
    trPr = tr.get_or_add_trPr()
    trHeight = OxmlElement("w:trHeight")
    trHeight.set(qn("w:val"), str(int(height_cm * 567)))  # 1 cm = 567 twips
    trHeight.set(qn("w:hRule"), "atLeast")
    trPr.append(trHeight)


def add_page_break(doc: Document):
    from docx.enum.text import WD_BREAK
    p = doc.add_paragraph()
    run = p.add_run()
    run.add_break(WD_BREAK.PAGE)


def add_horizontal_rule(doc: Document, color: str = "00878A", thickness: int = 12):
    p = doc.add_paragraph()
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(thickness))
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), color)
    pBdr.append(bottom)
    pPr.append(pBdr)
    return p


# ── Style helpers ──────────────────────────────────────────────────────────────

def setup_styles(doc: Document):
    """Tweak built-in styles so every heading looks on-brand."""
    style_map = {
        "Heading 1": (18, True, NAVY),
        "Heading 2": (14, True, TEAL),
        "Heading 3": (12, True, NAVY),
        "Normal":    (11, False, DGRAY),
    }
    for name, (size, bold, color) in style_map.items():
        try:
            s = doc.styles[name]
            s.font.size = Pt(size)
            s.font.bold = bold
            s.font.color.rgb = color
            s.font.name = "Calibri"
            if "Heading" in name:
                s.paragraph_format.space_before = Pt(14)
                s.paragraph_format.space_after  = Pt(4)
        except KeyError:
            pass


def h1(doc: Document, text: str):
    p = doc.add_heading(text, level=1)
    p.paragraph_format.space_before = Pt(18)
    return p


def h2(doc: Document, text: str):
    p = doc.add_heading(text, level=2)
    p.paragraph_format.space_before = Pt(12)
    return p


def h3(doc: Document, text: str):
    return doc.add_heading(text, level=3)


def para(doc: Document, text: str, size: int = 11, bold: bool = False,
         color: RGBColor = DGRAY, italic: bool = False, indent: float = 0.0):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(indent)
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run(text)
    run.font.size  = Pt(size)
    run.font.bold  = bold
    run.font.color.rgb = color
    run.font.italic = italic
    run.font.name  = "Calibri"
    return p


def bullet(doc: Document, text: str, level: int = 0, size: int = 11):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.left_indent  = Inches(0.3 + level * 0.25)
    p.paragraph_format.space_after  = Pt(3)
    run = p.add_run(text)
    run.font.size  = Pt(size)
    run.font.color.rgb = DGRAY
    run.font.name  = "Calibri"
    return p


def code_block(doc: Document, text: str):
    """Monospaced, light-gray-background block for code snippets."""
    p = doc.add_paragraph()
    p.paragraph_format.left_indent  = Inches(0.3)
    p.paragraph_format.right_indent = Inches(0.3)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after  = Pt(4)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), "F0F0F0")
    p._p.get_or_add_pPr().append(shd)
    run = p.add_run(text)
    run.font.name  = "Courier New"
    run.font.size  = Pt(9)
    run.font.color.rgb = RGBColor(0x1A, 0x1A, 0x6E)
    return p


def callout(doc: Document, text: str, kind: str = "info"):
    """Coloured callout box: info (teal) | warning (amber) | danger (red)."""
    fills   = {"info": "E6F4F5", "warning": "FFF3CD", "danger": "FDECEA"}
    borders = {"info": "00878A", "warning": "D47A00", "danger": "B31B1B"}
    icons   = {"info": "ℹ ", "warning": "⚠  ", "danger": "🚫  "}
    fill   = fills.get(kind, fills["info"])
    border = borders.get(kind, borders["info"])
    icon   = icons.get(kind, "")

    p = doc.add_paragraph()
    p.paragraph_format.left_indent  = Inches(0.2)
    p.paragraph_format.right_indent = Inches(0.2)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after  = Pt(6)
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    pPr.append(shd)
    pBdr = OxmlElement("w:pBdr")
    left = OxmlElement("w:left")
    left.set(qn("w:val"), "single")
    left.set(qn("w:sz"), "24")
    left.set(qn("w:space"), "4")
    left.set(qn("w:color"), border)
    pBdr.append(left)
    pPr.append(pBdr)
    run = p.add_run(icon + text)
    run.font.size  = Pt(10.5)
    run.font.color.rgb = RGBColor(*[int(border[i:i+2], 16) for i in (0, 2, 4)])
    run.font.name  = "Calibri"
    return p


def make_table(doc: Document, headers: list[str], rows: list[list[str]],
               col_widths: list[float] | None = None,
               header_bg: str = "002B5C", alt_row: bool = True,
               font_size: int = 10):
    """Create a styled table with navy header and alternating rows."""
    cols = len(headers)
    table = doc.add_table(rows=1 + len(rows), cols=cols)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.LEFT

    # Column widths
    if col_widths:
        for i, w in enumerate(col_widths):
            for cell in table.columns[i].cells:
                cell.width = Inches(w)

    # Header row
    hdr_row = table.rows[0]
    set_row_height(hdr_row, 0.75)
    for i, hdr in enumerate(headers):
        cell = hdr_row.cells[i]
        set_cell_bg(cell, header_bg)
        set_cell_borders(cell, 4, "FFFFFF")
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        run = p.add_run(hdr)
        run.font.bold  = True
        run.font.color.rgb = WHITE
        run.font.size  = Pt(font_size)
        run.font.name  = "Calibri"

    # Data rows
    for r_idx, row_data in enumerate(rows):
        row = table.rows[r_idx + 1]
        set_row_height(row, 0.6)
        bg = "FFFFFF" if (r_idx % 2 == 0 or not alt_row) else "F4F4F4"
        for c_idx, val in enumerate(row_data):
            cell = row.cells[c_idx]
            set_cell_bg(cell, bg)
            set_cell_borders(cell, 4, "DDDDDD")
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            run = p.add_run(val)
            run.font.size  = Pt(font_size)
            run.font.color.rgb = DGRAY
            run.font.name  = "Calibri"

    doc.add_paragraph()  # spacing after table
    return table


# ── Cover Page ─────────────────────────────────────────────────────────────────

def section_cover(doc: Document):
    doc.add_paragraph()
    doc.add_paragraph()
    doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("💊  MedGemma Prescription Review")
    r.font.size  = Pt(28)
    r.font.bold  = True
    r.font.color.rgb = NAVY
    r.font.name  = "Calibri"

    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r2 = p2.add_run(
        "A local-first prototype for AI-assisted prescription extraction,\n"
        "human-in-the-loop review, and swappable model backends"
    )
    r2.font.size   = Pt(14)
    r2.font.italic = True
    r2.font.color.rgb = TEAL
    r2.font.name   = "Calibri"

    doc.add_paragraph()
    add_horizontal_rule(doc)
    doc.add_paragraph()

    meta = [
        ("Version",     "1.0  —  Prototype / Evaluation"),
        ("Date",        "June 2026"),
        ("Status",      "Internal — Not for Clinical Use"),
        ("Audience",    "Engineering & Product Team"),
        ("Repo",        "medgemma-prescription-review/"),
    ]
    for label, value in meta:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rl = p.add_run(f"{label}:  ")
        rl.font.bold  = True
        rl.font.size  = Pt(11)
        rl.font.color.rgb = NAVY
        rl.font.name  = "Calibri"
        rv = p.add_run(value)
        rv.font.size  = Pt(11)
        rv.font.color.rgb = MGRAY
        rv.font.name  = "Calibri"

    doc.add_paragraph()
    doc.add_paragraph()
    callout(doc,
            "IMPORTANT: This document describes an evaluation prototype only. "
            "All extracted outputs are draft data requiring qualified human review "
            "before any clinical or operational use. This is NOT a medical device.",
            kind="danger")

    add_page_break(doc)


# ── Table of Contents (manual) ─────────────────────────────────────────────────

def section_toc(doc: Document):
    h1(doc, "Table of Contents")
    toc_entries = [
        ("1",  "Executive Summary", 3),
        ("2",  "Problem Statement", 3),
        ("3",  "Solution Overview", 4),
        ("4",  "Key Features", 4),
        ("5",  "System Architecture", 5),
        ("6",  "Data Flow — Step by Step", 6),
        ("7",  "OCR Pipeline", 7),
        ("8",  "Tech Stack", 8),
        ("9",  "Extraction Schema", 9),
        ("10", "Models and Their Usage", 11),
        ("11", "Reviewer UI Walkthrough", 13),
        ("12", "Export & Run Metadata", 14),
        ("13", "Sample Results & Quality Report", 15),
        ("14", "Setup & Installation", 16),
        ("15", "CLI Command Reference", 17),
        ("16", "Limitations & Safety", 18),
        ("17", "Azure Integration Roadmap", 19),
        ("18", "Glossary", 20),
    ]
    for num, title, _ in toc_entries:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(f"  {num}.  {title}")
        r.font.size  = Pt(11)
        r.font.color.rgb = MGRAY
        r.font.name  = "Calibri"
    add_page_break(doc)


# ── 1. Executive Summary ───────────────────────────────────────────────────────

def section_executive_summary(doc: Document):
    h1(doc, "1.  Executive Summary")
    para(doc,
         "MedGemma Prescription Review is an evaluation prototype that demonstrates "
         "how a large-language model (LLM) can be integrated into a prescription "
         "processing workflow. The system ingests scanned or photographed prescriptions "
         "(image or plain-text formats), applies a multi-step OCR pipeline to extract "
         "legible text, submits that text to a configurable AI model via a structured "
         "prompt, parses the JSON response into a validated Pydantic schema, stores "
         "every result in SQLite with a deterministic record ID, and surfaces results "
         "in an interactive Streamlit reviewer interface where a clinician or pharmacist "
         "can approve, edit with notes, or reject each extraction before export.")

    para(doc,
         "The prototype is provider-agnostic: swapping the AI backend requires "
         "changing one file. Two providers ship out of the box — a fast regex-based "
         "mock (zero dependencies, used in CI) and a Google Gemma 4 31B-IT integration "
         "(free Google AI Studio key). A path to real MedGemma (google/medgemma-4b-it "
         "on HuggingFace) is documented and requires only a new provider class "
         "implementing a two-method ABC.")

    h2(doc, "At a Glance")
    stats = [
        ("21",      "Fixture prescription images (Pillow-generated, 12 specialties)"),
        ("3",       "Plain-text fixture prescriptions (edge cases)"),
        ("83",      "Automated tests across 11 pytest modules"),
        ("2",       "Inference providers (Mock + Google Gemma 4 31B-IT)"),
        ("~90 %",   "Field extraction accuracy on printed / digital inputs"),
        ("0 %",     "Handwritten prescription accuracy (Tesseract limitation)"),
        ("100 %",   "parse_success rate across all fixture runs"),
        ("< 2 ms",  "Average mock provider latency per prescription"),
    ]
    make_table(doc,
               ["Metric", "Value"],
               [[k, v] for k, v in stats],
               col_widths=[1.8, 5.2])
    add_page_break(doc)


# ── 2. Problem Statement ───────────────────────────────────────────────────────

def section_problem(doc: Document):
    h1(doc, "2.  Problem Statement")
    para(doc,
         "Prescription handling in healthcare is predominantly manual, error-prone, "
         "and difficult to audit. The following four pain points motivated this prototype:")

    problems = [
        ("Manual transcription errors",
         "Clinicians hand-write or digitally create prescriptions in varied formats. "
         "Pharmacy staff must re-enter drug names, dosages, and instructions into "
         "dispensing systems. Transcription errors are a leading cause of adverse "
         "drug events (ADEs) — studies estimate 1.5 medication errors per hospital "
         "admission. Automated extraction provides a first-pass structured draft that "
         "a trained reviewer can validate, reducing manual key-strokes and catching "
         "gross misreads early."),
        ("Generic OCR tools lack medical context",
         "Off-the-shelf OCR tools extract raw text but have no concept of medication "
         "names, dosage units (mg, mcg, IU), frequency abbreviations (OD, BD, TDS, "
         "PRN), or Indian prescription conventions such as 60/M age shorthand or "
         "numbered medication lists '(1) Tab. Amlodipine 5 mg OD'. Without a "
         "domain-aware extraction layer, the OCR output is unstructured and requires "
         "as much manual effort as reading the original document."),
        ("No structured review workflow",
         "Even where extraction tools exist, there is typically no approval step. "
         "Extracted data flows directly into downstream systems without a human "
         "reviewing for confidence, completeness, or flagged uncertainty. This "
         "prototype introduces an explicit Approve / Edit-with-notes / Reject "
         "workflow that keeps a human in the loop at every step."),
        ("Lack of auditability",
         "Current processes do not capture which model version was used, what prompt "
         "template was applied, how long inference took, or what hardware the system "
         "ran on. Without this metadata, comparing model versions or reproducing a "
         "result is impossible. Every run in this system logs a structured JSONL "
         "record containing model_name, model_version, runtime, latency_ms, "
         "prompt_template, hardware_info, and parse_success."),
    ]

    for title, body in problems:
        h3(doc, title)
        para(doc, body)

    add_page_break(doc)


# ── 3. Solution Overview ───────────────────────────────────────────────────────

def section_solution(doc: Document):
    h1(doc, "3.  Solution Overview")
    para(doc,
         "The system is built as a modular Python pipeline where every major component "
         "sits behind an interface (ABC or protocol), making it straightforward to "
         "replace any layer without touching the others. The seven stages are:")

    stages = [
        ("1", "Ingest",
         "DocumentIngestionProvider scans a folder and produces Document objects "
         "for .txt files (read as text) and image files (.png .jpg .jpeg .tiff .bmp) "
         "opened as PIL Images. Unsupported file types are skipped with a warning."),
        ("2", "Preprocess (images only)",
         "ImagePreprocessor applies a deterministic sequence of resize, auto-contrast, "
         "contrast enhancement, and brightness adjustment to normalise image quality "
         "before OCR."),
        ("3", "OCR (images only)",
         "ocr_image() converts the preprocessed image to grayscale, scales the long "
         "side to 2400 px, applies Median denoising, UnsharpMask sharpening, Otsu "
         "adaptive binarisation, and runs Tesseract with PSM 6 → 4 → 3, keeping the "
         "longest result."),
        ("4", "Prompt Rendering",
         "render_extraction_prompt() loads a Jinja-like template from app/prompts/ "
         "and substitutes the source text (or a placeholder for image-only inputs). "
         "The default template is extraction_v1.txt."),
        ("5", "AI Inference",
         "The configured MedGemmaProvider receives the rendered prompt and optional "
         "PIL image. It returns a MedGemmaResponse containing raw_text, latency_ms, "
         "model_name, and model_version."),
        ("6", "Parse & Validate",
         "parse_extraction_response() finds the first JSON block in the raw response "
         "text and validates it against the Pydantic PrescriptionExtraction schema. "
         "Returns a ParseResult with extraction, success flag, and error message if "
         "parsing failed."),
        ("7", "Store, Log & Review",
         "The assembled PrescriptionRecord is upserted into SQLite via ReviewStore "
         "using a deterministic uuid5 record_id. RunLogger appends a JSONL entry. "
         "The Streamlit UI then surfaces every record for human review and export."),
    ]

    for num, title, body in stages:
        h3(doc, f"Step {num}: {title}")
        para(doc, body)

    add_page_break(doc)


# ── 4. Key Features ────────────────────────────────────────────────────────────

def section_features(doc: Document):
    h1(doc, "4.  Key Features")

    features = [
        ("Folder-based ingestion",
         ["Drop files into fixtures/images/ or fixtures/texts/ and run.",
          "Supports .txt, .png, .jpg, .jpeg, .tiff, .bmp.",
          "Mixed folders (text + images) handled automatically.",
          "Unreadable or unsupported files skipped with a printed warning."]),
        ("Five-step adaptive OCR",
         ["Scale to 2400 px long-side (upscale only — low-res photos are the common case).",
          "MedianFilter(3) removes salt-and-pepper noise before sharpening.",
          "UnsharpMask(radius=2, percent=150) recovers thin pen strokes.",
          "Otsu adaptive binarisation via numpy histogram — optimal for uneven phone-camera lighting.",
          "Tesseract tries PSM 6, 4, 3 in sequence; longest non-empty result is kept."]),
        ("Domain-aware extraction",
         ["Regex patterns handle Indian prescription formats: Name:, Age:, (1) numbered lists.",
          "60/M and 60/F age/gender shorthand parsed to numeric age.",
          "DD/MM/YYYY vs MM/DD/YYYY ambiguity resolved: if day > 12 it cannot be a month.",
          "OCR misreads of 'Dr.' (De., Dn., Di., dy.) matched by character class.",
          "DOB → derived age calculation using current date.",
          "uncertainty_notes surface every ambiguous field to the reviewer."]),
        ("Swappable AI providers",
         ["MedGemmaProvider ABC defines a single run(prompt, image) → MedGemmaResponse interface.",
          "MockMedGemmaProvider: pure regex, no GPU, no API key, used in CI.",
          "GoogleGemmaProvider: Gemma 4 31B-IT via Google AI Studio (free key), auto-retry on 503.",
          "Custom provider: implement the ABC and pass to Pipeline — no other changes needed."]),
        ("Pydantic v2 schema enforcement",
         ["PrescriptionExtraction and MedicationItem validated on every parse.",
          "parse_success=False recorded when model returns no valid JSON.",
          "All fields Optional[str] — null is an explicit signal, not a missing key.",
          "reviewer_notes auto-populated with parse error details on failure."]),
        ("Deterministic upserts (no duplicates)",
         ["record_id = uuid5(NAMESPACE_URL, file_path) — same file always maps to same ID.",
          "ON CONFLICT(record_id) DO UPDATE SET — safe to re-run pipeline on unchanged files.",
          "Re-running after adding new files only inserts records for new files."]),
        ("Interactive Streamlit reviewer UI",
         ["Left sidebar: folder selector, Run Pipeline button, status filter, file-type filter.",
          "Record list with colour-coded status badges (pending/approved/edited/rejected).",
          "Split view: source image or text on left, extracted fields + raw JSON + run metadata on right.",
          "Approve (one click), Edit with notes (text area + save), Reject.",
          "JSON and CSV export buttons."]),
        ("Structured export",
         ["JSON: one file per record, all fields including run metadata.",
          "CSV: one row per medication with record_id, source_file, hospital, patient, prescriber, date columns.",
          "Both formats written to data/exports/ by default."]),
        ("Full audit trail",
         ["JSONL run log at data/run_log.jsonl with one entry per document processed.",
          "Each entry captures model_name, model_version, runtime, latency_ms, "
          "prompt_template, parse_success, hardware_info (os, machine, processor)."]),
        ("83 automated tests",
         ["11 pytest modules covering ingestion, OCR, schema, pipeline, store, export, "
          "run logger, parser, providers, prompt rendering, and UI flows.",
          "No network calls in CI — all tests run with MockMedGemmaProvider.",
          "Deterministic record IDs verified explicitly."]),
    ]

    for title, points in features:
        h2(doc, title)
        for pt in points:
            bullet(doc, pt)
        doc.add_paragraph()

    add_page_break(doc)


# ── 5. System Architecture ─────────────────────────────────────────────────────

def section_architecture(doc: Document):
    h1(doc, "5.  System Architecture")

    para(doc,
         "The codebase is organised around a strict adapter / port pattern. Each "
         "top-level concern lives in its own file; every component is independently "
         "testable and replaceable. The diagram below summarises the relationships:")

    doc.add_paragraph()
    code_block(doc,
        "┌─────────────────────────────────────────────────────────────────────┐\n"
        "│                     PRESCRIPTION REVIEW SYSTEM                     │\n"
        "├──────────────────┬──────────────────┬──────────────────────────────┤\n"
        "│  INPUT LAYER     │  PROCESSING      │  OUTPUT / REVIEW LAYER       │\n"
        "│                  │  LAYER           │                              │\n"
        "│  fixtures/texts/ │                  │  ReviewStore (SQLite)        │\n"
        "│  fixtures/images/│→ Pipeline ──────→│  RunLogger  (JSONL)          │\n"
        "│                  │  │               │  ExportWriter (JSON + CSV)   │\n"
        "│  DocumentIngestion│  │               │  Streamlit UI                │\n"
        "│  Provider        │  ▼               │                              │\n"
        "│                  │  ImagePreprocessor│                             │\n"
        "│                  │  + ocr_image()   │                              │\n"
        "│                  │  │               │                              │\n"
        "│                  │  ▼               │                              │\n"
        "│                  │  render_extraction│                             │\n"
        "│                  │  _prompt()       │                              │\n"
        "│                  │  │               │                              │\n"
        "│                  │  ▼               │                              │\n"
        "│                  │  MedGemmaProvider│                              │\n"
        "│                  │  (ABC)           │                              │\n"
        "│                  │  │               │                              │\n"
        "│                  │  ▼               │                              │\n"
        "│                  │  parse_extraction│                              │\n"
        "│                  │  _response()     │                              │\n"
        "└──────────────────┴──────────────────┴──────────────────────────────┘"
    )

    h2(doc, "Component Reference")
    make_table(doc,
        ["File / Directory", "Class / Function", "Responsibility"],
        [
            ["app/ingestion.py",    "DocumentIngestionProvider",    "Folder scan; routes .txt vs image files"],
            ["app/preprocessor.py", "ImagePreprocessor, ocr_image()","Pillow pipeline + 5-step Tesseract OCR"],
            ["app/prompts/",        "render_extraction_prompt()",    "Template loader; injects source_text"],
            ["app/providers/base.py","MedGemmaProvider (ABC)",       "Provider interface: run(prompt, image)"],
            ["app/providers/mock_provider.py","MockMedGemmaProvider","Regex extraction; zero dependencies"],
            ["app/providers/google_gemma_provider.py","GoogleGemmaProvider","Gemma 4 31B-IT via google-genai"],
            ["app/parser.py",       "parse_extraction_response()",  "JSON parsing + Pydantic validation"],
            ["app/schema.py",       "PrescriptionRecord et al.",     "All Pydantic models (v2)"],
            ["app/store.py",        "ReviewStore",                   "SQLite CRUD + ON CONFLICT upsert"],
            ["app/run_logger.py",   "RunLogger, get_hardware_info()","JSONL run log + system metadata"],
            ["app/export.py",       "ExportWriter",                  "JSON per record; CSV per medication"],
            ["app/pipeline.py",     "Pipeline",                      "Orchestrates all processing stages"],
            ["ui/app.py",           "Streamlit app",                 "Review UI: filter, inspect, approve/reject"],
            ["run_pipeline.py",     "CLI entry point",               "argparse flags: --provider, --folder, --export"],
            ["scripts/",            "Utility scripts",               "Image generation, presentation, inspection"],
        ],
        col_widths=[2.2, 2.4, 3.4],
        font_size=9,
    )
    add_page_break(doc)


# ── 6. Data Flow ───────────────────────────────────────────────────────────────

def section_dataflow(doc: Document):
    h1(doc, "6.  Data Flow — Step by Step")
    para(doc,
         "The following sequence describes exactly what happens when the pipeline "
         "processes a single prescription image from disk to reviewer UI.")

    steps = [
        ("Step 1 — File Discovery",
         'DocumentIngestionProvider("fixtures/images") calls load_all() which '
         'glob-searches for *.png, *.jpg, *.jpeg, *.tiff, *.bmp, *.txt. '
         'Each file becomes a Document(file_name, file_path, input_type, text|image).'),
        ("Step 2 — Image Preprocessing",
         "For image documents, Pipeline.run_document() calls "
         "self.preprocessor.process(doc.image). ImagePreprocessor applies: "
         "RGB conversion → proportional resize (max 1024×1280 px) → autocontrast "
         "(clips 1% of histogram) → contrast ×1.3 → brightness ×1.1. "
         "The result is a clean PIL Image ready for both OCR and optional vision-model input."),
        ("Step 3 — OCR Text Extraction",
         "If use_ocr=True (default), ocr_image(preprocessed_image) is called. "
         "Internally this further converts to grayscale, scales to 2400 px long side, "
         "applies MedianFilter → UnsharpMask → Otsu binarisation, then runs Tesseract "
         "with PSM 6, 4, 3. The best (longest) result is cleaned of noise lines and "
         "returned as plain text (source_text)."),
        ("Step 4 — Prompt Rendering",
         "render_extraction_prompt(source_text, template_name='extraction_v1.txt') "
         "loads the template from app/prompts/extraction_v1.txt and substitutes the "
         "OCR text between delimiters. If source_text is empty or contains the "
         "NO_TEXT_PLACEHOLDER, the template signals an image-only input."),
        ("Step 5 — AI Inference",
         "self.provider.run(prompt, image=preprocessed_image) is called. "
         "The active provider sends the prompt (and optionally the image for "
         "vision-capable models) to its backend and returns MedGemmaResponse "
         "(raw_text, latency_ms, model_name, model_version)."),
        ("Step 6 — JSON Parsing",
         "parse_extraction_response(response.raw_text) searches for the first "
         "```json ... ``` fence or bare { ... } block in the raw text. The JSON is "
         "parsed and passed to PrescriptionExtraction.model_validate(). Returns "
         "ParseResult(extraction, success=True/False, error=None|str)."),
        ("Step 7 — Record Assembly",
         "A PrescriptionRecord is assembled with:\n"
         "  record_id = str(uuid.uuid5(uuid.NAMESPACE_URL, doc.file_path))\n"
         "  source_file = doc.file_path\n"
         "  extracted = parse_result.extraction\n"
         "  run_metadata = RunMetadata(model, version, runtime, latency, template, hw, success)\n"
         "  review = ReviewInfo(status='pending')"),
        ("Step 8 — Persist",
         "self.store.save(record) executes an INSERT OR REPLACE (ON CONFLICT upsert) "
         "into the records table keyed on record_id. Running the pipeline twice on the "
         "same folder updates existing records without creating duplicates."),
        ("Step 9 — Run Log",
         "self.run_logger.log(record) appends one JSON line to data/run_log.jsonl. "
         "Each line is a self-contained audit entry: record_id, source_file, model, "
         "latency_ms, parse_success, hardware_info, timestamp."),
        ("Step 10 — Review",
         "The Streamlit UI (ui/app.py) reads all records from ReviewStore. The reviewer "
         "selects a record, sees the source image or text on the left and extracted "
         "fields / raw JSON / run metadata on the right, then clicks Approve, Edit, or "
         "Reject. Status and reviewer_notes are written back to ReviewStore."),
        ("Step 11 — Export",
         "ExportWriter.write_json(records, output_path) and "
         "ExportWriter.write_csv(records, output_path) produce files in data/exports/. "
         "The CSV is medication-level (one row per medication item) to support "
         "spreadsheet analysis."),
    ]

    for title, body in steps:
        h3(doc, title)
        para(doc, body)

    add_page_break(doc)


# ── 7. OCR Pipeline ────────────────────────────────────────────────────────────

def section_ocr(doc: Document):
    h1(doc, "7.  OCR Pipeline")
    para(doc,
         "Raw prescription images vary enormously in quality — phone camera shots, "
         "flatbed scans, fax prints, and high-resolution digital renders all require "
         "different treatment. The OCR pipeline applies a deterministic five-step "
         "transformation sequence designed to maximise Tesseract accuracy across "
         "all of these inputs.")

    h2(doc, "Step-by-Step Pipeline")
    steps = [
        ("1", "Grayscale + Scale to 2400 px",
         "Convert to L (greyscale) then upscale so the longest dimension reaches "
         "2400 px using LANCZOS resampling. Only upscaling is performed — "
         "high-resolution images are left unchanged. Tesseract accuracy degrades "
         "sharply below ~150 dpi; at 2400 px a typical A5 prescription page is "
         "well above this threshold."),
        ("2", "Median Denoise — MedianFilter(3)",
         "A 3×3 median kernel replaces each pixel with the median value of its "
         "neighbourhood. This eliminates salt-and-pepper noise (single-pixel "
         "artefacts common in JPEG compression and scanner speckle) without "
         "blurring the edges of thin pen strokes."),
        ("3", "Unsharp Mask — radius=2, percent=150, threshold=3",
         "Sharpens edges by subtracting a blurred version of the image from itself. "
         "The threshold parameter (3) prevents noise from being amplified in "
         "near-uniform areas. This step recovers thin handwriting strokes and "
         "fine printed text that would otherwise binarise to 'white' after thresholding."),
        ("4", "Otsu Adaptive Binarisation",
         "Computes the globally optimal binarisation threshold by maximising the "
         "between-class variance of the foreground and background pixel distributions "
         "(Nobuyuki Otsu, 1979). Implemented via numpy histogram accumulation rather "
         "than a fixed hardcoded threshold. Outperforms fixed-threshold binarisation "
         "on images with uneven illumination — for example, a prescription photographed "
         "under overhead lighting with a shadow across one corner."),
        ("5", "Tesseract PSM 6 → PSM 4 → PSM 3",
         "Tesseract is invoked three times with different page-segmentation modes:\n"
         "  PSM 6 — assume a single uniform block of text\n"
         "  PSM 4 — assume a single column of variable-sized text\n"
         "  PSM 3 — fully automatic page segmentation (Tesseract default)\n"
         "OEM 1 (LSTM neural engine) is preferred; OEM 3 (combined) is the fallback "
         "if the LSTM data files are absent. The candidate with the most non-whitespace "
         "characters is kept. A post-processing pass drops lines shorter than 2 "
         "characters and lines consisting entirely of symbol characters (|, -, =, #)."),
    ]

    for num, title, body in steps:
        h3(doc, f"Step {num}: {title}")
        para(doc, body)

    h2(doc, "OCR Configuration Reference")
    make_table(doc,
        ["Parameter", "Value", "Rationale"],
        [
            ["Target long side",   "2400 px",                "~200 dpi at A5 — Tesseract sweet spot"],
            ["MedianFilter kernel","3 × 3",                   "Removes noise without blurring strokes"],
            ["UnsharpMask radius", "2 px",                    "Covers thin pen stroke width"],
            ["UnsharpMask percent","150 %",                   "Enough gain without over-sharpening"],
            ["UnsharpMask threshold","3",                     "Protects flat areas from noise amplification"],
            ["Binarisation",       "Otsu (numpy histogram)",  "Adapts to uneven lighting"],
            ["PSM order",          "6, 4, 3",                 "Uniform block first; fallback to auto"],
            ["OEM order",          "1 (LSTM), then 3",        "LSTM more accurate; OEM 3 as safety net"],
            ["Noise line filter",  "len < 2 or all-symbols",  "Drops Tesseract-generated garbage lines"],
        ],
        col_widths=[1.8, 2.2, 4.0],
        font_size=10,
    )

    callout(doc,
            "Known limitation: Tesseract cannot read cursive handwriting regardless of "
            "pipeline tuning. Fixture prescriptions p04–p06 (real handwritten scans) "
            "return all-null extractions. A vision-capable multimodal LLM — such as the "
            "real MedGemma 4B-IT or GPT-4o — is required to handle handwritten inputs. "
            "The GoogleGemmaProvider can accept images directly by setting "
            "supports_vision=True once the upstream model endpoint supports it.",
            kind="warning")

    add_page_break(doc)


# ── 8. Tech Stack ──────────────────────────────────────────────────────────────

def section_techstack(doc: Document):
    h1(doc, "8.  Tech Stack")
    para(doc,
         "The project uses only well-maintained open-source packages with permissive "
         "licences. No proprietary SDK is required. The only paid/credentialed service "
         "is the Google AI Studio API key (free tier).")

    make_table(doc,
        ["Layer", "Package / Tool", "Version", "Notes"],
        [
            ["Language",           "Python",              "3.11+",    "3.14 works; avoid 3.14 + CPU PyTorch (segfault risk)"],
            ["Schema validation",  "pydantic",            "v2",       "BaseModel, model_validate, model_dump_json, model_dump"],
            ["Persistence",        "sqlite3",             "stdlib",   "ON CONFLICT upsert; per-call connections (no _conn attr)"],
            ["Reviewer UI",        "streamlit",           "1.35+",    "Sidebar filters, image preview, approve/edit/reject tabs"],
            ["Image handling",     "Pillow (PIL)",        "10+",      "Resize, contrast, denoise, sharpen, binarise, PNG gen"],
            ["OCR engine",         "pytesseract",         "0.3+",     "Wrapper for Tesseract 5 — must be installed separately"],
            ["OCR binary",         "Tesseract OCR",       "5.x",      "Windows: installer; Linux: apt install tesseract-ocr"],
            ["Adaptive threshold", "numpy",               "1.24+",    "Otsu histogram accumulation in _otsu_threshold()"],
            ["AI inference",       "google-genai",        "1.x",      "genai.Client; Gemma 4 31B-IT via Google AI Studio"],
            ["Testing",            "pytest",              "8+",       "83 tests, 11 modules, no network calls in CI"],
            ["Env secrets",        "python-dotenv",       "1.x",      ".env loaded at startup; .gitignore covers .env"],
            ["PPT generation",     "python-pptx",         "1.0.2",    "Used by scripts/generate_presentation.py"],
            ["DOCX generation",    "python-docx",         "1.2.0",    "Used by scripts/generate_document.py"],
            ["CLI",                "argparse",            "stdlib",   "run_pipeline.py flags: --provider, --folder, --export"],
            ["Hot-reload",         ".streamlit/config.toml","—",      "fileWatcherType = auto"],
        ],
        col_widths=[1.8, 1.8, 1.0, 3.4],
        font_size=9,
    )

    h2(doc, "Installation")
    code_block(doc,
        "# 1. Create and activate a virtual environment\n"
        "python -m venv .venv\n"
        ".venv\\Scripts\\activate          # Windows\n"
        "source .venv/bin/activate         # macOS / Linux\n\n"
        "# 2. Install dependencies\n"
        "pip install -r requirements.txt\n\n"
        "# 3. Install Tesseract OCR binary\n"
        "#    Windows: https://github.com/UB-Mannheim/tesseract/wiki\n"
        "#    Ubuntu:  sudo apt install tesseract-ocr\n\n"
        "# 4. Set your Google AI Studio API key (optional — only for GoogleGemmaProvider)\n"
        "echo GOOGLE_API_KEY=your_key_here > .env\n\n"
        "# 5. Generate fixture images\n"
        "python scripts/generate_prescription_images.py"
    )
    add_page_break(doc)


# ── 9. Extraction Schema ───────────────────────────────────────────────────────

def section_schema(doc: Document):
    h1(doc, "9.  Extraction Schema")
    para(doc,
         "All data is modelled as Pydantic v2 BaseModel classes in app/schema.py. "
         "Every field is Optional[str] (or Optional[datetime]) to represent "
         "extractable-but-missing information explicitly as null rather than silently "
         "omitting it. This allows downstream reviewers to distinguish 'model returned "
         "nothing' from 'field was not in the document'.")

    h2(doc, "PrescriptionRecord — Top-level container")
    make_table(doc,
        ["Field", "Type", "Description"],
        [
            ["record_id",    "str",                    "uuid5(NAMESPACE_URL, file_path) — deterministic, dedup-safe"],
            ["source_file",  "str",                    "Absolute path to the ingested file"],
            ["method",       "str",                    "Always 'medgemma' (audit marker)"],
            ["extracted",    "PrescriptionExtraction", "All fields extracted from the prescription"],
            ["review",       "ReviewInfo",             "Human review status and notes"],
            ["run_metadata", "RunMetadata",            "Model, latency, hardware, template, success flag"],
        ],
        col_widths=[1.8, 2.0, 4.2]
    )

    h2(doc, "PrescriptionExtraction")
    make_table(doc,
        ["Field", "Type", "Example / Notes"],
        [
            ["hospital_name",     "str | None", "Apollo Hospitals"],
            ["hospital_address",  "str | None", "154/11 Bannerghatta Road, Bangalore 560076"],
            ["patient_name",      "str | None", "Arjun Mehta"],
            ["patient_age",       "str | None", "'38'  — numeric string; derived from DOB if needed"],
            ["prescriber_name",   "str | None", "Dr. P. Sharma"],
            ["prescription_date", "str | None", "2024-06-15  (normalised to YYYY-MM-DD)"],
            ["medications",       "list[MedicationItem]", "One entry per prescribed drug"],
        ],
        col_widths=[1.8, 1.4, 4.8]
    )

    h2(doc, "MedicationItem")
    make_table(doc,
        ["Field", "Type", "Example / Notes"],
        [
            ["medication_name",     "str | None", "Amlodipine"],
            ["dosage",              "str | None", "'5'"],
            ["unit",               "str | None", "mg | mcg | ml | g | IU | units"],
            ["frequency",          "str | None", "OD | BD | TDS | QID | PRN"],
            ["route",              "str | None", "oral | inhaler | IV | topical | SC"],
            ["duration",           "str | None", "'30 days' | '2 weeks'"],
            ["special_instructions","str | None","Take with food. Avoid grapefruit juice."],
            ["uncertainty_notes",  "str | None", "Populated when confidence is low — surfaces to reviewer"],
        ],
        col_widths=[2.0, 1.2, 4.8]
    )

    h2(doc, "ReviewInfo")
    make_table(doc,
        ["Field", "Type", "Values / Notes"],
        [
            ["status",         "ReviewStatus (enum)", "pending | approved | edited | rejected"],
            ["reviewer_notes", "str | None",          "Free-text note added by the reviewer on Edit/Reject"],
            ["reviewed_at",    "datetime | None",     "UTC timestamp of last review action"],
        ],
        col_widths=[1.8, 2.0, 4.2]
    )

    h2(doc, "RunMetadata")
    make_table(doc,
        ["Field", "Type", "Example"],
        [
            ["model_name",     "str",            "'medgemma' | 'gemma'"],
            ["model_version",  "str | None",     "'mock-1.0' | 'models/gemma-4-31b-it'"],
            ["runtime",        "RuntimeMode",    "mock | local | hosted"],
            ["latency_ms",     "float | None",   "1.42 (mock)  /  3240.0 (Google)"],
            ["prompt_template","str | None",     "'extraction_v1.txt'"],
            ["hardware_info",  "dict | None",    "{'os_version': 'Windows 11', 'machine': 'AMD64', 'processor': '...'}"],
            ["parse_success",  "bool | None",    "True if a valid JSON block was found in model output"],
        ],
        col_widths=[1.8, 1.5, 4.7]
    )

    h2(doc, "Sample JSON Record")
    code_block(doc,
        '{\n'
        '  "record_id": "3a9f1c2e-...",\n'
        '  "source_file": "fixtures/images/sample_prescription_10.png",\n'
        '  "method": "medgemma",\n'
        '  "extracted": {\n'
        '    "hospital_name": "Apollo Hospitals",\n'
        '    "hospital_address": "154/11 Bannerghatta Road, Bangalore 560076",\n'
        '    "patient_name": "Arjun Mehta",\n'
        '    "patient_age": "38",\n'
        '    "prescriber_name": "Dr. P. Sharma",\n'
        '    "prescription_date": "2024-06-15",\n'
        '    "medications": [\n'
        '      {\n'
        '        "medication_name": "Amlodipine",\n'
        '        "dosage": "5",\n'
        '        "unit": "mg",\n'
        '        "frequency": "OD",\n'
        '        "route": "oral",\n'
        '        "duration": "30 days",\n'
        '        "special_instructions": null,\n'
        '        "uncertainty_notes": null\n'
        '      }\n'
        '    ]\n'
        '  },\n'
        '  "review": {\n'
        '    "status": "pending",\n'
        '    "reviewer_notes": null,\n'
        '    "reviewed_at": null\n'
        '  },\n'
        '  "run_metadata": {\n'
        '    "model_name": "medgemma",\n'
        '    "model_version": "mock-1.0",\n'
        '    "runtime": "mock",\n'
        '    "latency_ms": 1.42,\n'
        '    "prompt_template": "extraction_v1.txt",\n'
        '    "hardware_info": {\n'
        '      "os_version": "Windows 11",\n'
        '      "machine": "AMD64",\n'
        '      "processor": "Intel Core i7-1165G7"\n'
        '    },\n'
        '    "parse_success": true\n'
        '  }\n'
        '}'
    )
    add_page_break(doc)


# ── 10. Models and Their Usage ─────────────────────────────────────────────────

def section_models(doc: Document):
    h1(doc, "10.  Models and Their Usage")
    para(doc,
         "The system is provider-agnostic by design. All providers implement the same "
         "MedGemmaProvider ABC defined in app/providers/base.py. Swapping providers "
         "requires only changing the provider= argument passed to Pipeline(). "
         "No other code needs to change.")

    h2(doc, "Provider ABC — app/providers/base.py")
    code_block(doc,
        "from abc import ABC, abstractmethod\n"
        "from typing import Optional\n"
        "from PIL import Image\n"
        "from app.schema import RuntimeMode\n\n"
        "class MedGemmaProvider(ABC):\n"
        "    runtime: RuntimeMode   # declared on the subclass\n\n"
        "    @abstractmethod\n"
        "    def run(\n"
        "        self,\n"
        "        prompt: str,\n"
        "        image: Optional[Image.Image] = None,\n"
        "    ) -> MedGemmaResponse:\n"
        "        ...\n\n"
        "class MedGemmaResponse:\n"
        "    raw_text: str\n"
        "    latency_ms: float\n"
        "    model_name: str\n"
        "    model_version: Optional[str]"
    )

    h2(doc, "Provider 1: MockMedGemmaProvider")
    para(doc, "File: app/providers/mock_provider.py | runtime = RuntimeMode.mock")
    para(doc,
         "The mock provider uses regex pattern matching against the OCR text to extract "
         "each field. It has no AI component, requires no GPU, no API key, and no "
         "network connection. It is the default provider for local development and CI.")

    h3(doc, "What it handles")
    points = [
        "Hospital name: regex anchored to Hospital|Clinic|Medical|Health|Centre keywords",
        "Hospital address: matches street number + road type keywords",
        "Patient name: Name:/Patient:/Pt. prefixes; OCR artifact '= ' between colon and name",
        "Patient age: 'Age: 52 yrs' / '60/M' shorthand / DOB-derived calculation",
        "Prescriber: 'Dr.' + OCR misread variants (De., Dn., Di., dy.) via char class [yrneo]",
        "Date: YYYY-MM-DD → DD/MM/YYYY (DD>12 auto-detect) → DD/MM/YY → DD Mon YYYY",
        "Medications: split on numbered list (1. / (1)) or Tab./Cap./Inj. prefixes",
    ]
    for pt in points:
        bullet(doc, pt)

    h3(doc, "Usage")
    code_block(doc,
        "from app.providers import MockMedGemmaProvider\n"
        "from app.pipeline import Pipeline\n"
        "from app.store import ReviewStore\n\n"
        "store = ReviewStore('data/reviews.db')\n"
        "pipeline = Pipeline(provider=MockMedGemmaProvider(), store=store)\n"
        "records = pipeline.run_folder('fixtures/images')"
    )

    callout(doc,
            "The mock provider has no medical understanding. It works reliably on "
            "clean printed prescriptions but may miss fields on noisy or ambiguous "
            "inputs. Use it for development and testing only.",
            kind="info")

    h2(doc, "Provider 2: GoogleGemmaProvider")
    para(doc, "File: app/providers/google_gemma_provider.py | runtime = RuntimeMode.hosted")
    para(doc,
         "Sends the extraction prompt to Gemma 4 31B-IT via the Google AI Studio API "
         "using the google-genai SDK. This is the closest freely available substitute "
         "for real MedGemma — it is a capable instruction-tuned large language model "
         "that understands medical terminology and can handle ambiguous, abbreviation-heavy "
         "prescription text.")

    make_table(doc,
        ["Property", "Value"],
        [
            ["Model ID (default)", "models/gemma-4-31b-it"],
            ["API",                "Google AI Studio — google-genai SDK (genai.Client)"],
            ["Cost",               "Free tier available at aistudio.google.com"],
            ["Vision support",     "Text-only by default; supports_vision=True enables image upload"],
            ["Retry policy",       "Auto-retries on HTTP 503 up to 3 times with 15-second delay"],
            ["Env variable",       "GOOGLE_API_KEY (set in .env file)"],
            ["Switching model",    "Change MODEL_ID constant in google_gemma_provider.py"],
        ],
        col_widths=[2.2, 5.8]
    )

    h3(doc, "Usage")
    code_block(doc,
        "# .env\n"
        "GOOGLE_API_KEY=AIza...\n\n"
        "# Python\n"
        "from app.providers.google_gemma_provider import GoogleGemmaProvider\n"
        "from app.pipeline import Pipeline\n"
        "from app.store import ReviewStore\n\n"
        "provider = GoogleGemmaProvider()   # reads GOOGLE_API_KEY from env\n"
        "store = ReviewStore('data/reviews.db')\n"
        "pipeline = Pipeline(provider=provider, store=store)\n"
        "records = pipeline.run_folder('fixtures/images')"
    )

    h2(doc, "Provider 3 (Roadmap): Real MedGemma — google/medgemma-4b-it")
    para(doc,
         "google/medgemma-4b-it is a multimodal medical LLM fine-tuned by Google on "
         "clinical text and medical imaging data. It is publicly available on HuggingFace "
         "under a usage-gated licence (must agree to the Google Health AI terms). "
         "A local implementation requires only a new provider class:")

    code_block(doc,
        "# app/providers/medgemma_local_provider.py\n"
        "from transformers import AutoTokenizer, AutoModelForCausalLM\n"
        "from .base import MedGemmaProvider, MedGemmaResponse\n"
        "from app.schema import RuntimeMode\n\n"
        "class LocalMedGemmaProvider(MedGemmaProvider):\n"
        "    runtime = RuntimeMode.local\n\n"
        "    def __init__(self, model_path: str = 'google/medgemma-4b-it'):\n"
        "        self.tokenizer = AutoTokenizer.from_pretrained(model_path)\n"
        "        self.model = AutoModelForCausalLM.from_pretrained(\n"
        "            model_path, torch_dtype='auto', device_map='auto'\n"
        "        )\n\n"
        "    def run(self, prompt, image=None):\n"
        "        inputs = self.tokenizer(prompt, return_tensors='pt').to(self.model.device)\n"
        "        out = self.model.generate(**inputs, max_new_tokens=512)\n"
        "        raw = self.tokenizer.decode(out[0], skip_special_tokens=True)\n"
        "        return MedGemmaResponse(raw_text=raw, latency_ms=0,\n"
        "                                model_name='medgemma',\n"
        "                                model_version='google/medgemma-4b-it')"
    )

    make_table(doc,
        ["Requirement", "Details"],
        [
            ["HuggingFace account",    "Free — agree to Google Health AI usage terms for medgemma-4b-it"],
            ["HF_TOKEN",               "Set in .env as HF_TOKEN=hf_xxx... (excluded from git)"],
            ["Python version",         "3.11 or 3.12 recommended (segfault risk on 3.14 + CPU PyTorch)"],
            ["GPU (recommended)",       "16 GB VRAM for 4B model; CPU inference possible but very slow"],
            ["Dependencies",           "pip install transformers torch accelerate"],
            ["Vision (multimodal)",    "Use transformers AutoProcessor + image_to_tensor for image inputs"],
        ],
        col_widths=[2.2, 5.8]
    )

    h2(doc, "Adding a Custom Provider")
    para(doc, "Any endpoint can be wrapped in 30 lines:")
    code_block(doc,
        "from app.providers.base import MedGemmaProvider, MedGemmaResponse\n"
        "from app.schema import RuntimeMode\n\n"
        "class AzureMLProvider(MedGemmaProvider):\n"
        "    runtime = RuntimeMode.hosted\n\n"
        "    def __init__(self, endpoint_url, api_key):\n"
        "        self.url = endpoint_url\n"
        "        self.key = api_key\n\n"
        "    def run(self, prompt, image=None):\n"
        "        import requests, time\n"
        "        t0 = time.perf_counter()\n"
        "        resp = requests.post(self.url,\n"
        "            headers={'Authorization': f'Bearer {self.key}'},\n"
        "            json={'prompt': prompt})\n"
        "        return MedGemmaResponse(\n"
        "            raw_text=resp.json()['output'],\n"
        "            latency_ms=(time.perf_counter()-t0)*1000,\n"
        "            model_name='azure-medgemma',\n"
        "            model_version=resp.json().get('model_version')\n"
        "        )"
    )
    add_page_break(doc)


# ── 11. Reviewer UI Walkthrough ────────────────────────────────────────────────

def section_ui(doc: Document):
    h1(doc, "11.  Reviewer UI Walkthrough")
    para(doc,
         "The Streamlit reviewer UI is the primary interface for healthcare staff. "
         "It provides everything needed to inspect, validate, and export prescription "
         "extractions without any knowledge of the underlying code.")

    h2(doc, "Launching the UI")
    code_block(doc, "streamlit run ui/app.py")
    para(doc, "Opens in the default browser at http://localhost:8501")

    h2(doc, "Left Sidebar")
    sidebar = [
        ("Input folder selector",
         "Defaults to fixtures/images. Change to any folder containing prescriptions."),
        ("Run Pipeline button",
         "Triggers pipeline.run_folder() for the selected folder. Progress is printed "
         "to the terminal. Results appear in the record list immediately on completion."),
        ("Filter by status",
         "Dropdown: All / pending / approved / edited / rejected. "
         "Useful for reviewing only unprocessed (pending) records."),
        ("Filter by file type",
         "Dropdown: All / text / image. Allows focusing on one input type."),
        ("Record list",
         "All matching records displayed with file name and colour-coded status badge:\n"
         "  Yellow dot = pending\n"
         "  Green dot  = approved\n"
         "  Blue dot   = edited\n"
         "  Red dot    = rejected"),
    ]
    for title, body in sidebar:
        h3(doc, title)
        para(doc, body)

    h2(doc, "Main Area — Record Detail")
    para(doc,
         "Clicking a record in the sidebar list opens the detail view. The view is "
         "split into two columns:")

    h3(doc, "Left Column: Source Prescription")
    bullet(doc, "Image inputs: displayed as a scaled-down preview using st.image().")
    bullet(doc, "Text inputs: raw text shown in a code block using st.text_area().")

    h3(doc, "Right Column: Tabs")
    tabs = [
        ("Extracted Fields",
         "Displays all PrescriptionExtraction fields (hospital, address, patient, age, "
         "prescriber, date) followed by a sub-table of all MedicationItem fields. "
         "Null values are shown as '—'."),
        ("Raw JSON",
         "Full JSON dump of the extracted field including the raw model output. "
         "Useful for debugging or when the extraction looks wrong."),
        ("Run Metadata",
         "Shows model_name, model_version, runtime, latency_ms, prompt_template, "
         "parse_success, and hardware_info. Allows the reviewer to understand "
         "which model and version produced the extraction."),
    ]
    for title, body in tabs:
        h3(doc, title)
        para(doc, body)

    h2(doc, "Review Actions")
    make_table(doc,
        ["Button", "Action", "When to Use"],
        [
            ["Approve",  "Sets status = 'approved', reviewed_at = now()",
             "Extraction is correct and complete"],
            ["Edit",     "Opens a text area for reviewer_notes; sets status = 'edited'",
             "Extraction needs a note or minor correction annotation"],
            ["Reject",   "Opens a text area for reviewer_notes; sets status = 'rejected'",
             "Extraction is incorrect, incomplete, or from a handwritten prescription"],
        ],
        col_widths=[1.0, 3.0, 4.0]
    )

    h2(doc, "Export")
    bullet(doc, "Download JSON — exports all records in the current filter as a JSON array.")
    bullet(doc, "Download CSV — exports medication-level rows for all records in current filter.")
    bullet(doc, "Files are also written to data/exports/ on disk when Run Pipeline is executed.")

    add_page_break(doc)


# ── 12. Export & Run Metadata ──────────────────────────────────────────────────

def section_export(doc: Document):
    h1(doc, "12.  Export & Run Metadata")

    h2(doc, "JSON Export")
    para(doc,
         "ExportWriter.write_json(records, path) serialises a list of PrescriptionRecord "
         "objects to a JSON array using model_dump_json(). One file contains all records. "
         "Default path: data/exports/prescriptions.json")

    h2(doc, "CSV Export")
    para(doc,
         "ExportWriter.write_csv(records, path) produces a medication-level CSV where each "
         "row represents one medication item. This format is more convenient for "
         "spreadsheet analysis and downstream dispensing system imports.")
    para(doc, "CSV columns:")
    csv_cols = [
        "record_id", "source_file", "review_status", "hospital_name", "hospital_address",
        "patient_name", "patient_age", "prescriber_name", "prescription_date",
        "medication_name", "dosage", "unit", "frequency", "route", "duration",
        "special_instructions", "uncertainty_notes",
        "model_name", "model_version", "runtime", "latency_ms",
        "prompt_template", "parse_success",
    ]
    code_block(doc, ", ".join(csv_cols))

    h2(doc, "JSONL Run Log")
    para(doc,
         "RunLogger appends one JSON line per document to data/run_log.jsonl. "
         "This log is append-only and never overwritten. It supports retrospective "
         "analysis such as 'which model version had the highest latency last Tuesday?'")
    code_block(doc,
        '{"record_id": "3a9f...", "source_file": "fixtures/images/p10.png",\n'
        ' "model_name": "medgemma", "model_version": "mock-1.0",\n'
        ' "runtime": "mock", "latency_ms": 1.42,\n'
        ' "prompt_template": "extraction_v1.txt", "parse_success": true,\n'
        ' "hardware_info": {"os_version": "Windows 11", "machine": "AMD64",\n'
        '                   "processor": "Intel Core i7"},\n'
        ' "timestamp": "2026-06-17T10:23:44.123456"}'
    )

    add_page_break(doc)


# ── 13. Sample Results ─────────────────────────────────────────────────────────

def section_results(doc: Document):
    h1(doc, "13.  Sample Results & Quality Report")
    para(doc,
         "The fixture dataset comprises 21 prescription images and 3 plain-text "
         "prescriptions covering a range of Indian hospital formats, medical specialties, "
         "and OCR difficulty levels.")

    h2(doc, "Fixture Dataset Summary")
    make_table(doc,
        ["Range", "Count", "Type", "Specialties / Notes"],
        [
            ["p01–p03", "3", "Plain text",
             "English prescription format; full field coverage; edge cases"],
            ["p04–p06", "3", "Handwritten scan",
             "Real scanned handwriting; Tesseract returns empty — all fields null"],
            ["p07–p09", "3", "Printed image (early)",
             "City Care Hospital, Sri Sai Clinic — partial extraction (no age on p08)"],
            ["p10–p13", "4", "Pillow-generated (v1)",
             "Apollo, Narayana, Cloudnine, Medanta — all key fields extracted"],
            ["p14–p21", "8", "Pillow-generated (v2)",
             "Fortis Neuro, Manipal Derm, BGS Ortho, Sakra Psych, Aster Pulm, "
             "St. Johns Endo, MS Ramaiah Nephro, Jayadeva Cardio"],
        ],
        col_widths=[0.9, 0.7, 1.5, 5.0]
    )

    h2(doc, "Field Extraction Accuracy — Mock Provider")
    make_table(doc,
        ["Image", "Hospital", "Patient", "Age", "Prescriber", "Medications", "Date"],
        [
            ["p01–p03 (text)",    "✓ 3/3", "✓ 3/3", "✓ 3/3", "✓ 3/3", "✓ Full",  "✓ 3/3"],
            ["p04–p06 (written)", "✗ 0/3", "✗ 0/3", "✗ 0/3", "✗ 0/3", "✗ 0/3",   "✗ 0/3"],
            ["p07 City Care",     "✓",     "Partial","✓ 52",  "✓",      "2 drugs",  "—"],
            ["p08 Sri Sai",       "✓",     "Partial","—",     "✓",      "2 drugs",  "—"],
            ["p10 Apollo",        "✓",     "✓",      "✓ 38",  "✓",      "3 drugs",  "✓"],
            ["p11 Narayana",      "✓",     "✓",      "✓ 62",  "✓",      "4 drugs",  "✓"],
            ["p12 Cloudnine",     "✓",     "✓",      "✓ 29",  "✓",      "3 drugs",  "✓"],
            ["p13 Medanta",       "✓",     "—",      "OCR: SS","✓",     "4 drugs",  "✓"],
            ["p14 Fortis Neuro",  "✓",     "—",      "✓ 45",  "✓",      "3 drugs",  "✓"],
            ["p15 Manipal Derm",  "✓",     "—",      "✓ 32",  "✓",      "4 drugs",  "✓"],
            ["p16 BGS Ortho",     "✓",     "—",      "—",     "✓",      "5 drugs",  "✓"],
            ["p17 Sakra Psych",   "✓",     "—",      "✓ 27",  "✓",      "3 drugs",  "✓"],
            ["p18 Aster Pulm",    "✓",     "—",      "—",     "✓",      "4 drugs",  "✓"],
            ["p19 St.Johns Endo", "✓",     "—",      "✓ 55",  "✓",      "4 drugs",  "✓"],
            ["p20 MS Ramaiah",    "✓",     "—",      "✓ 68",  "✓",      "5 drugs",  "✓"],
            ["p21 Jayadeva",      "✓",     "—",      "✓ 72",  "✓",      "6 drugs",  "✓"],
        ],
        col_widths=[1.6, 1.0, 1.0, 1.0, 1.0, 1.2, 1.2],
        font_size=9
    )

    h2(doc, "Known OCR Issues")
    make_table(doc,
        ["Image", "Issue", "Root Cause", "Workaround / Fix"],
        [
            ["p13",     "Age reads as 'SS' not '55'",
             "OCR confuses digit 5 with letter S in certain fonts",
             "Use require-digit pattern (\\d{2,3}); GoogleGemmaProvider reads correctly"],
            ["p16, p18","Age not extracted",
             "Age label missing or in unexpected format in generated image",
             "Add explicit 'Age:' label when generating images; or use LLM extraction"],
            ["p04–p06", "All fields null",
             "Tesseract cannot read cursive handwriting",
             "Use vision-capable model (Google Gemma with supports_vision=True, or MedGemma)"],
            ["p07–p09", "Patient name partial",
             "OCR inserts '= ' between 'Name:' and the name value",
             "Regex pattern uses (?:=\\s*)? to absorb the artefact — fixed in mock provider"],
        ],
        col_widths=[0.9, 1.6, 2.3, 3.2],
        font_size=9
    )
    add_page_break(doc)


# ── 14. Setup & Installation ───────────────────────────────────────────────────

def section_setup(doc: Document):
    h1(doc, "14.  Setup & Installation")

    h2(doc, "Prerequisites")
    prereqs = [
        "Python 3.11 or 3.12 (3.14 works but avoid CPU PyTorch on 3.14 due to segfault risk)",
        "Tesseract OCR 5.x — download installer for Windows from the UB-Mannheim GitHub releases page",
        "Git (to clone the repository)",
        "Google AI Studio API key (optional — only for GoogleGemmaProvider)",
    ]
    for p in prereqs:
        bullet(doc, p)

    h2(doc, "First-Time Setup")
    code_block(doc,
        "# Clone and enter the project\n"
        "git clone <repo-url>\n"
        "cd medgemma-prescription-review\n\n"
        "# Create virtual environment\n"
        "python -m venv .venv\n"
        ".venv\\Scripts\\activate          # Windows PowerShell\n"
        "# source .venv/bin/activate       # macOS / Linux\n\n"
        "# Install all Python dependencies\n"
        "pip install -r requirements.txt\n\n"
        "# (Optional) set Google AI key\n"
        "# Create a .env file in the project root:\n"
        "# GOOGLE_API_KEY=AIza...\n\n"
        "# Generate the 21 fixture prescription images\n"
        "python scripts/generate_prescription_images.py\n\n"
        "# Run all tests to verify the installation\n"
        "pytest -v\n\n"
        "# Run the pipeline (mock provider by default)\n"
        "python run_pipeline.py\n\n"
        "# Launch the Streamlit reviewer UI\n"
        "streamlit run ui/app.py"
    )

    h2(doc, "Project File Structure")
    code_block(doc,
        "medgemma-prescription-review/\n"
        "  app/\n"
        "    ingestion.py          # DocumentIngestionProvider\n"
        "    preprocessor.py       # ImagePreprocessor + ocr_image()\n"
        "    pipeline.py           # Pipeline orchestrator\n"
        "    parser.py             # parse_extraction_response()\n"
        "    schema.py             # All Pydantic models\n"
        "    store.py              # ReviewStore (SQLite)\n"
        "    run_logger.py         # RunLogger (JSONL)\n"
        "    export.py             # ExportWriter (JSON + CSV)\n"
        "    prompts/\n"
        "      extraction_v1.txt   # Prompt template\n"
        "    providers/\n"
        "      base.py             # MedGemmaProvider ABC\n"
        "      mock_provider.py    # MockMedGemmaProvider\n"
        "      google_gemma_provider.py  # GoogleGemmaProvider\n"
        "  ui/\n"
        "    app.py                # Streamlit reviewer UI\n"
        "  tests/                  # 83 pytest tests (11 modules)\n"
        "  fixtures/\n"
        "    texts/                # 3 plain-text prescriptions\n"
        "    images/               # 21 prescription images\n"
        "  scripts/\n"
        "    generate_prescription_images.py\n"
        "    generate_presentation.py\n"
        "    generate_document.py\n"
        "  data/\n"
        "    reviews.db            # SQLite database (git-ignored)\n"
        "    run_log.jsonl         # Append-only run audit log\n"
        "    exports/              # JSON and CSV export output\n"
        "  docs/\n"
        "    README.md             # Full technical documentation\n"
        "    MedGemma_Prescription_Review.pptx\n"
        "    MedGemma_Prescription_Review.docx\n"
        "  .env                    # Secrets (git-ignored)\n"
        "  .gitignore\n"
        "  requirements.txt\n"
        "  run_pipeline.py         # CLI entry point\n"
        "  README.md               # Quick-start guide"
    )
    add_page_break(doc)


# ── 15. CLI Command Reference ──────────────────────────────────────────────────

def section_cli(doc: Document):
    h1(doc, "15.  CLI Command Reference")

    commands = [
        ("Run pipeline (mock provider)",
         "python run_pipeline.py"),
        ("Run pipeline (Google Gemma provider)",
         "python run_pipeline.py --provider google"),
        ("Run on a specific folder",
         "python run_pipeline.py --folder path/to/prescriptions"),
        ("Export JSON and CSV after pipeline",
         "python run_pipeline.py --export"),
        ("Launch Streamlit reviewer UI",
         "streamlit run ui/app.py"),
        ("Run all tests",
         "pytest -v"),
        ("Run a specific test module",
         "pytest tests/test_pipeline.py -v"),
        ("Reset the database (stop Streamlit first!)",
         "Remove-Item -Force data\\reviews.db   # PowerShell\n"
         "rm data/reviews.db                    # bash"),
        ("Generate fixture images",
         "python scripts/generate_prescription_images.py"),
        ("Generate this Word document",
         "python scripts/generate_document.py"),
        ("Generate PowerPoint presentation",
         "python scripts/generate_presentation.py"),
        ("Inspect PPT for layout issues",
         "python scripts/_inspect_ppt.py"),
        ("View run log",
         "Get-Content data\\run_log.jsonl   # PowerShell\n"
         "cat data/run_log.jsonl            # bash"),
    ]

    make_table(doc,
        ["Operation", "Command"],
        [[op, cmd] for op, cmd in commands],
        col_widths=[2.8, 5.2],
        font_size=10
    )

    callout(doc,
            "Always stop Streamlit before deleting data/reviews.db. "
            "On Windows, Streamlit holds the SQLite file open and 'del' will "
            "silently fail while the process is running. Use Remove-Item -Force "
            "only after the Streamlit server is terminated.",
            kind="warning")

    add_page_break(doc)


# ── 16. Limitations & Safety ───────────────────────────────────────────────────

def section_limitations(doc: Document):
    h1(doc, "16.  Limitations & Safety")

    callout(doc,
            "This is an evaluation prototype, NOT a medical device or clinical tool. "
            "All extraction outputs must be reviewed and verified by a qualified "
            "healthcare professional before use in any clinical or operational context.",
            kind="danger")

    limitations = [
        ("Handwritten prescriptions",
         "Tesseract cannot read cursive or stylised handwriting. Fixtures p04–p06 "
         "demonstrate this — all fields return null. A multimodal LLM with vision "
         "capability (real MedGemma, GPT-4o, or Gemini Pro Vision) is required for "
         "handwritten inputs."),
        ("OCR accuracy on low-quality scans",
         "Heavily degraded images (fax prints, extreme rotation, severe underexposure) "
         "will produce noisy OCR text that reduces extraction quality. The Otsu + "
         "multi-PSM pipeline handles moderate cases but cannot recover fundamentally "
         "unreadable images."),
        ("Mock provider has no medical understanding",
         "MockMedGemmaProvider uses regex only. It will fail silently on formats it "
         "was not explicitly designed for (e.g., non-Indian prescription layouts, "
         "handwritten abbreviations, non-standard drug name formats)."),
        ("No real MedGemma connected",
         "google/medgemma-4b-it on HuggingFace requires agreeing to Google Health AI "
         "usage terms, an HF PRO account or local GPU (>= 8 GB VRAM), and Python <= 3.12. "
         "The GoogleGemmaProvider (Gemma 4 31B-IT) is the currently working AI backend."),
        ("No real prescription data in the repository",
         "The repository must not contain real prescriptions, patient data, or any PHI. "
         ".gitignore covers data/, fixtures/real/, and .env. "
         "All 21 fixture images are synthetically generated using Pillow."),
        ("SQLite file locking on Windows",
         "Streamlit holds data/reviews.db open while running. Attempting to delete the "
         "file while Streamlit is running will silently fail on Windows. "
         "Always stop Streamlit before resetting the database."),
        ("Not production-ready",
         "The prototype has no authentication, no role-based access control, no "
         "encryption at rest, no rate limiting, and no deployment infrastructure. "
         "These must all be implemented before any production or clinical deployment."),
        ("Extraction gaps identified in testing",
         "patient_age: OCR can read '55' as 'SS' (digit / letter confusion in some fonts)\n"
         "prescription_date: DD/MM/YYYY auto-detection only works when DD > 12\n"
         "prescriber_name: Depends on OCR rendering 'Dr.' correctly; mitigated by char class pattern"),
    ]

    for title, body in limitations:
        h3(doc, title)
        para(doc, body)

    add_page_break(doc)


# ── 17. Azure Integration Roadmap ─────────────────────────────────────────────

def section_azure(doc: Document):
    h1(doc, "17.  Azure Integration Roadmap")
    para(doc,
         "Every adapter boundary in the system maps to a managed Azure service. "
         "Because each component is behind an interface, swapping to the Azure "
         "counterpart requires changing one file — the Pipeline constructor, the "
         "store backend, or the provider class. No other code changes.")

    make_table(doc,
        ["Adapter", "Current Implementation", "Azure Swap-in"],
        [
            ["DocumentIngestionProvider\n(app/ingestion.py)",
             "Local folder scan (glob)",
             "Azure Blob Storage trigger or Service Bus message → BlobIngestionProvider"],
            ["ocr_image()\n(app/preprocessor.py)",
             "Pillow + Tesseract 5\n(Otsu, multi-PSM)",
             "Azure Document Intelligence (prebuilt-read) — handles handwriting, tables, stamps"],
            ["MedGemmaProvider\n(app/providers/)",
             "Mock (regex) or\nGoogle Gemma 4 31B-IT",
             "Azure ML online endpoint or Azure AI Foundry (MedGemma, GPT-4o, Phi-3-med)"],
            ["ReviewStore\n(app/store.py)",
             "SQLite (file-based)",
             "Azure Cosmos DB (Serverless) or Azure SQL Database / PostgreSQL Flexible Server"],
            ["ExportWriter\n(app/export.py)",
             "Local JSON + CSV files\n(data/exports/)",
             "Azure Blob Storage output binding; Event Hub for downstream consumers"],
            ["Pipeline\n(app/pipeline.py)",
             "Single process,\nsynchronous",
             "Azure Durable Functions (fan-out over blob container, fan-in with aggregator)"],
            ["RunLogger\n(app/run_logger.py)",
             "Append-only JSONL file\n(data/run_log.jsonl)",
             "Azure Monitor + Application Insights (structured logging, dashboards, alerts)"],
            ["Reviewer UI\n(ui/app.py)",
             "Local Streamlit server\n(localhost:8501)",
             "Azure Container Apps or Azure App Service (Streamlit containerised)"],
        ],
        col_widths=[2.2, 2.3, 3.5],
        font_size=9
    )

    h2(doc, "Phased Migration Plan")
    phases = [
        ("Phase 1 — Cloud storage",
         "Move the SQLite database to Azure Cosmos DB or Azure SQL. "
         "This is a single-file change (app/store.py). "
         "All other components remain unchanged."),
        ("Phase 2 — Managed OCR",
         "Replace ocr_image() with an Azure Document Intelligence call. "
         "This eliminates the Tesseract dependency, adds handwriting support, "
         "and provides a managed SLA."),
        ("Phase 3 — Managed inference",
         "Replace GoogleGemmaProvider with an Azure ML endpoint or AI Foundry deployment. "
         "Real MedGemma 4B-IT can be deployed as an Azure ML managed online endpoint."),
        ("Phase 4 — Serverless orchestration",
         "Wrap Pipeline.run_document() in an Azure Durable Function. "
         "Each blob upload triggers ingestion; the fan-out pattern processes "
         "multiple prescriptions in parallel."),
        ("Phase 5 — Security & compliance",
         "Add Azure Active Directory authentication to the Streamlit UI, "
         "Azure Key Vault for secrets, encryption at rest (Azure Storage CMK), "
         "and Azure Policy for PHI data governance."),
    ]
    for title, body in phases:
        h3(doc, title)
        para(doc, body)

    add_page_break(doc)


# ── 18. Glossary ───────────────────────────────────────────────────────────────

def section_glossary(doc: Document):
    h1(doc, "18.  Glossary")
    terms = [
        ("ABC", "Abstract Base Class — Python mechanism for defining interfaces."),
        ("Adaptive binarisation", "Converting a grayscale image to black/white using a threshold computed from the image itself rather than a fixed value."),
        ("BD", "Bis die — twice daily (prescription frequency abbreviation)."),
        ("DOB", "Date of Birth."),
        ("EMU", "English Metric Unit — PowerPoint's native coordinate unit (914,400 EMU = 1 inch)."),
        ("IU", "International Unit — a dosage unit for vitamins, hormones, and biological substances."),
        ("JSONL", "JSON Lines — a text format where each line is a valid JSON object. Used for the run log."),
        ("LLM", "Large Language Model — AI system trained on large text corpora, capable of text generation and extraction."),
        ("MCQ", "Medication clarity question — uncertainty surfaced in uncertainty_notes for reviewer attention."),
        ("OD", "Omni die — once daily (prescription frequency abbreviation)."),
        ("OEM", "OCR Engine Mode (Tesseract). OEM 1 = LSTM neural engine; OEM 3 = combined legacy + LSTM."),
        ("Otsu binarisation", "Threshold selection algorithm that maximises between-class variance of pixel intensity histogram."),
        ("PHI", "Protected Health Information — patient identifiers covered by HIPAA / DPDP Act regulations."),
        ("PSM", "Page Segmentation Mode (Tesseract). Controls how the engine divides the image into text regions."),
        ("Pydantic v2", "Python data validation library. model_validate() parses dicts; model_dump_json() serialises."),
        ("PRN", "Pro re nata — as needed (prescription frequency abbreviation)."),
        ("QID", "Quater in die — four times daily (prescription frequency abbreviation)."),
        ("TDS / TID", "Ter die sumendum / three times daily (prescription frequency abbreviation)."),
        ("upsert", "INSERT OR REPLACE with ON CONFLICT — inserts a new row or updates an existing one atomically."),
        ("uuid5", "UUID version 5 — deterministic UUID derived from a namespace and a name (file path). Same input always produces the same UUID."),
    ]
    make_table(doc,
        ["Term", "Definition"],
        [[t, d] for t, d in terms],
        col_widths=[2.0, 6.0],
        font_size=10
    )


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    doc = Document()

    # Page margins
    for section in doc.sections:
        section.top_margin    = Cm(2.0)
        section.bottom_margin = Cm(2.0)
        section.left_margin   = Cm(2.5)
        section.right_margin  = Cm(2.5)

    setup_styles(doc)

    section_cover(doc)
    section_toc(doc)
    section_executive_summary(doc)
    section_problem(doc)
    section_solution(doc)
    section_features(doc)
    section_architecture(doc)
    section_dataflow(doc)
    section_ocr(doc)
    section_techstack(doc)
    section_schema(doc)
    section_models(doc)
    section_ui(doc)
    section_export(doc)
    section_results(doc)
    section_setup(doc)
    section_cli(doc)
    section_limitations(doc)
    section_azure(doc)
    section_glossary(doc)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT_PATH))
    print(f"Saved: {OUT_PATH}")


if __name__ == "__main__":
    main()
