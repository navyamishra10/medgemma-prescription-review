"""
Generate a PowerPoint presentation for the MedGemma Prescription Review project.
Output: docs/MedGemma_Prescription_Review.pptx
"""
from __future__ import annotations
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

# ── Colour palette ─────────────────────────────────────────────────────────────
NAVY        = RGBColor(0x00, 0x2B, 0x5C)   # deep navy — headers / title bg
TEAL        = RGBColor(0x00, 0x87, 0x8A)   # teal accent — bullets, highlights
LIGHT_BLUE  = RGBColor(0xD6, 0xEE, 0xF2)  # very light blue — section bg
WHITE       = RGBColor(0xFF, 0xFF, 0xFF)
DARK_GRAY   = RGBColor(0x2D, 0x2D, 0x2D)
MID_GRAY    = RGBColor(0x55, 0x55, 0x55)
LIGHT_GRAY  = RGBColor(0xF4, 0xF4, 0xF4)
GREEN       = RGBColor(0x1A, 0x7A, 0x4A)
AMBER       = RGBColor(0xD4, 0x7A, 0x00)
RED         = RGBColor(0xB3, 0x1B, 0x1B)

SLIDE_W = Inches(13.33)
SLIDE_H = Inches(7.5)

OUT_PATH = Path("docs/MedGemma_Prescription_Review.pptx")


# ── Helpers ────────────────────────────────────────────────────────────────────

def new_prs() -> Presentation:
    prs = Presentation()
    prs.slide_width  = SLIDE_W
    prs.slide_height = SLIDE_H
    return prs


def blank_slide(prs: Presentation):
    blank_layout = prs.slide_layouts[6]  # completely blank
    return prs.slides.add_slide(blank_layout)


def rect(slide, l, t, w, h, fill: RGBColor, alpha: int = 255):
    from pptx.util import Inches
    shape = slide.shapes.add_shape(1, l, t, w, h)  # MSO_SHAPE_TYPE.RECTANGLE = 1
    shape.line.fill.background()
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    return shape


def txt(
    slide,
    text: str,
    l, t, w, h,
    size: int = 18,
    bold: bool = False,
    italic: bool = False,
    color: RGBColor = DARK_GRAY,
    align=PP_ALIGN.LEFT,
    wrap: bool = True,
    valign=None,
):
    from pptx.enum.text import MSO_ANCHOR
    txb = slide.shapes.add_textbox(l, t, w, h)
    txb.word_wrap = wrap
    tf = txb.text_frame
    tf.word_wrap = wrap
    if valign:
        tf.vertical_anchor = valign
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    return txb


def add_bullet_box(
    slide,
    bullets: list[str | tuple],
    l, t, w, h,
    size: int = 16,
    color: RGBColor = DARK_GRAY,
    bullet_color: RGBColor = TEAL,
    indent_levels: list[int] | None = None,
):
    """
    bullets: list of strings or (text, level) tuples where level 0=main, 1=sub
    """
    from pptx.util import Pt
    txb = slide.shapes.add_textbox(l, t, w, h)
    txb.word_wrap = True
    tf = txb.text_frame
    tf.word_wrap = True

    first = True
    for i, item in enumerate(bullets):
        if isinstance(item, tuple):
            text, level = item
        else:
            text, level = item, 0

        if first:
            p = tf.paragraphs[0]
            first = False
        else:
            p = tf.add_paragraph()

        p.level = level
        indent = "    " * level
        run = p.add_run()
        bullet_char = "•" if level == 0 else "◦"
        run.text = f"{indent}{bullet_char}  {text}"
        run.font.size = Pt(size - level * 1.5)
        run.font.color.rgb = color
        p.space_after = Pt(4 if level == 0 else 2)


def divider(slide, t, color: RGBColor = TEAL, thickness: int = 2):
    line = slide.shapes.add_connector(1, Inches(0.4), t, SLIDE_W - Inches(0.8), t)
    line.line.color.rgb = color
    line.line.width = Pt(thickness)


def section_header(slide, title: str, subtitle: str = ""):
    rect(slide, 0, 0, SLIDE_W, SLIDE_H, LIGHT_GRAY)
    rect(slide, 0, 0, Inches(0.18), SLIDE_H, TEAL)
    txt(
        slide, title,
        Inches(0.5), Inches(2.8), SLIDE_W - Inches(1), Inches(1.2),
        size=40, bold=True, color=NAVY, align=PP_ALIGN.CENTER,
    )
    if subtitle:
        txt(
            slide, subtitle,
            Inches(0.5), Inches(4.1), SLIDE_W - Inches(1), Inches(0.8),
            size=22, color=MID_GRAY, align=PP_ALIGN.CENTER,
        )


def content_header(slide, title: str):
    rect(slide, 0, 0, SLIDE_W, Inches(1.1), NAVY)
    txt(
        slide, title,
        Inches(0.4), Inches(0.15), SLIDE_W - Inches(0.8), Inches(0.8),
        size=28, bold=True, color=WHITE,
    )
    rect(slide, 0, Inches(1.1), SLIDE_W, Inches(0.05), TEAL)


def slide_number(slide, num: int):
    txt(
        slide, str(num),
        SLIDE_W - Inches(0.6), SLIDE_H - Inches(0.35),
        Inches(0.5), Inches(0.3),
        size=11, color=MID_GRAY, align=PP_ALIGN.RIGHT,
    )


def info_card(slide, l, t, w, h, title: str, body: str, title_bg=NAVY, body_bg=WHITE):
    rect(slide, l, t, w, Inches(0.42), title_bg)
    txt(slide, title, l + Inches(0.12), t + Inches(0.05), w - Inches(0.24), Inches(0.34),
        size=14, bold=True, color=WHITE)
    rect(slide, l, t + Inches(0.42), w, h - Inches(0.42), body_bg)
    txt(slide, body, l + Inches(0.12), t + Inches(0.5), w - Inches(0.24), h - Inches(0.6),
        size=12, color=DARK_GRAY, wrap=True)


# ── Slides ─────────────────────────────────────────────────────────────────────

def slide_title(prs):
    slide = blank_slide(prs)
    rect(slide, 0, 0, SLIDE_W, SLIDE_H, NAVY)
    rect(slide, 0, 0, Inches(0.3), SLIDE_H, TEAL)
    rect(slide, 0, SLIDE_H - Inches(1.4), SLIDE_W, Inches(1.4), TEAL)

    txt(slide, "💊", Inches(0.6), Inches(0.8), Inches(1.2), Inches(1.0), size=48, color=WHITE)

    txt(
        slide, "MedGemma Prescription Review",
        Inches(0.5), Inches(1.9), SLIDE_W - Inches(1), Inches(1.3),
        size=42, bold=True, color=WHITE,
    )
    txt(
        slide,
        "A local-first prototype for AI-assisted prescription extraction,\nhuman-in-the-loop review, and swappable model backends",
        Inches(0.5), Inches(3.3), SLIDE_W - Inches(1), Inches(1.0),
        size=20, color=RGBColor(0xB0, 0xD4, 0xE8), italic=True,
    )
    txt(
        slide, "Evaluation Prototype  ·  Not a Clinical Tool  ·  All Outputs Require Human Review",
        Inches(0.5), SLIDE_H - Inches(1.2), SLIDE_W - Inches(1), Inches(0.5),
        size=13, color=WHITE, align=PP_ALIGN.CENTER,
    )


def slide_agenda(prs):
    slide = blank_slide(prs)
    rect(slide, 0, 0, SLIDE_W, SLIDE_H, LIGHT_GRAY)
    content_header(slide, "Agenda")

    topics = [
        "01  Problem Statement",
        "02  What We Built",
        "03  Key Features",
        "04  System Architecture",
        "05  Data Flow",
        "06  OCR Pipeline",
        "07  Tech Stack",
        "08  Extraction Schema",
        "09  Inference Providers",
        "10  Reviewer UI",
        "11  Sample Results",
        "12  Limitations & Safety",
        "13  Azure Integration Roadmap",
    ]

    col1 = topics[:7]
    col2 = topics[7:]

    for i, t in enumerate(col1):
        txt(slide, t, Inches(0.5), Inches(1.3 + i * 0.72), Inches(6), Inches(0.65),
            size=15, color=DARK_GRAY)

    for i, t in enumerate(col2):
        txt(slide, t, Inches(7.0), Inches(1.3 + i * 0.72), Inches(6), Inches(0.65),
            size=15, color=DARK_GRAY)

    slide_number(slide, 2)


def slide_problem(prs):
    slide = blank_slide(prs)
    rect(slide, 0, 0, SLIDE_W, SLIDE_H, WHITE)
    content_header(slide, "Problem Statement")

    # Pain points
    pain = [
        ("Prescription handling is manual & error-prone",
         "Clinicians hand-write or type prescriptions; transcription errors cause adverse drug events."),
        ("Existing OCR tools lack medical context",
         "Generic OCR extracts raw text but cannot identify drug names, dosages, or frequencies reliably."),
        ("No structured review workflow",
         "Extracted data goes unverified — there is no approve / reject / edit step before data is used."),
        ("No auditability",
         "Run metadata (model, latency, prompt used) is not captured, making comparison impossible."),
    ]

    icons = ["⚠", "🔍", "📋", "📊"]
    colors = [RGBColor(0xB3, 0x1B, 0x1B), AMBER, NAVY, TEAL]

    for i, ((title, body), icon, col) in enumerate(zip(pain, icons, colors)):
        x = Inches(0.4 + (i % 2) * 6.4)
        y = Inches(1.35 + (i // 2) * 2.7)
        w = Inches(6.0)
        h = Inches(2.4)
        rect(slide, x, y, w, h, LIGHT_GRAY)
        rect(slide, x, y, Inches(0.1), h, col)
        txt(slide, icon, x + Inches(0.18), y + Inches(0.1), Inches(0.6), Inches(0.6),
            size=26, color=col)
        txt(slide, title, x + Inches(0.85), y + Inches(0.12), w - Inches(1.0), Inches(0.5),
            size=15, bold=True, color=DARK_GRAY)
        txt(slide, body, x + Inches(0.18), y + Inches(0.7), w - Inches(0.35), Inches(1.5),
            size=13, color=MID_GRAY, wrap=True)

    slide_number(slide, 3)


def slide_what_we_built(prs):
    slide = blank_slide(prs)
    rect(slide, 0, 0, SLIDE_W, SLIDE_H, WHITE)
    content_header(slide, "What We Built")

    txt(
        slide,
        "A modular, local-first evaluation prototype that connects prescription ingestion → OCR → "
        "AI extraction → structured schema → human review → export.",
        Inches(0.5), Inches(1.2), SLIDE_W - Inches(1), Inches(0.8),
        size=16, color=MID_GRAY, wrap=True,
    )

    steps = [
        ("📂", "Ingest", "Folder scan\n.txt + images\n(.png .jpg .bmp\n.jpeg .tiff)"),
        ("🔬", "OCR", "Tesseract 5\nOtsu threshold\nMulti-PSM\nDenoised"),
        ("🤖", "AI Extract", "MockProvider\nor Google\nGemma 4 31B\nvia prompt"),
        ("📐", "Parse &\nValidate", "JSON from\nraw output\nPydantic v2\nschema"),
        ("💾", "Store", "SQLite upsert\nDeterministic\nrecord_id\n(uuid5)"),
        ("👁", "Review", "Streamlit UI\nApprove /\nEdit /\nReject"),
        ("📤", "Export", "JSON per\nrecord\nCSV per\nmedication"),
    ]

    arrow_y = Inches(3.85)
    box_y   = Inches(2.3)
    bw = Inches(1.6)
    bh = Inches(2.8)
    gap = Inches(0.25)
    start_x = Inches(0.35)

    for i, (icon, title, body) in enumerate(steps):
        x = start_x + i * (bw + gap)
        rect(slide, x, box_y, bw, bh, NAVY)
        txt(slide, icon, x + Inches(0.05), box_y + Inches(0.1), bw, Inches(0.55),
            size=22, color=WHITE, align=PP_ALIGN.CENTER)
        txt(slide, title, x + Inches(0.05), box_y + Inches(0.65), bw, Inches(0.55),
            size=13, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
        txt(slide, body, x + Inches(0.05), box_y + Inches(1.2), bw - Inches(0.1), Inches(1.45),
            size=11, color=RGBColor(0xB0, 0xD4, 0xE8), align=PP_ALIGN.CENTER)

        if i < len(steps) - 1:
            ax = x + bw + Inches(0.02)
            txt(slide, "→", ax, arrow_y, gap + Inches(0.1), Inches(0.4),
                size=18, bold=True, color=TEAL, align=PP_ALIGN.CENTER)

    slide_number(slide, 4)


def slide_features(prs):
    slide = blank_slide(prs)
    rect(slide, 0, 0, SLIDE_W, SLIDE_H, WHITE)
    content_header(slide, "Key Features")

    features = [
        ("📂 Ingestion", [
            "Folder-based — drop files and run",
            "Supports .txt, .png, .jpg, .jpeg, .tiff, .bmp",
            "Skips unreadable files with warning",
        ]),
        ("🔬 Smart OCR", [
            "Scale to 2400px → denoise → sharpen",
            "Otsu adaptive binarisation (numpy)",
            "Tries PSM 6, 4, 3 — keeps best result",
        ]),
        ("📐 Structured Extraction", [
            "Hospital, patient, age, prescriber, date",
            "Per-medication: name, dose, unit, frequency,\n    route, duration, instructions",
            "Uncertainty notes on every ambiguous field",
        ]),
        ("👁 Reviewer UI", [
            "Filter by status AND file type",
            "Source image preview + extracted fields side-by-side",
            "Approve / Edit with notes / Reject",
        ]),
        ("💾 Reliable Persistence", [
            "Deterministic record ID (uuid5 of file path)",
            "ON CONFLICT upsert — safe to re-run",
            "No duplicates on pipeline reruns",
        ]),
        ("📤 Export & Audit", [
            "JSON (one object per record)",
            "CSV (one row per medication)",
            "JSONL run log — model, latency, hardware",
        ]),
    ]

    cols = 3
    bw = Inches(4.1)
    bh = Inches(2.45)
    gx = Inches(0.18)
    gy = Inches(0.22)
    start_x = Inches(0.35)
    start_y = Inches(1.25)

    for i, (title, bullets) in enumerate(features):
        col = i % cols
        row = i // cols
        x = start_x + col * (bw + gx)
        y = start_y + row * (bh + gy)
        rect(slide, x, y, bw, bh, LIGHT_GRAY)
        rect(slide, x, y, bw, Inches(0.45), TEAL)
        txt(slide, title, x + Inches(0.12), y + Inches(0.05), bw - Inches(0.2), Inches(0.38),
            size=14, bold=True, color=WHITE)
        add_bullet_box(slide, bullets,
                       x + Inches(0.08), y + Inches(0.5),
                       bw - Inches(0.15), bh - Inches(0.55),
                       size=12, color=DARK_GRAY)

    slide_number(slide, 5)


def slide_architecture(prs):
    slide = blank_slide(prs)
    rect(slide, 0, 0, SLIDE_W, SLIDE_H, WHITE)
    content_header(slide, "System Architecture")

    # Left column — component table
    components = [
        ("app/ingestion.py",    "DocumentIngestionProvider",  "Routes .txt / image files by extension"),
        ("app/preprocessor.py", "ImagePreprocessor + ocr_image()", "Pillow pipeline + Tesseract OCR"),
        ("app/prompts/",        "render_extraction_prompt()", "Template loader, $source_text substitution"),
        ("app/providers/",      "MedGemmaProvider (ABC)",     "Mock · Google Gemma · custom endpoint"),
        ("app/parser.py",       "parse_extraction_response()","JSON extraction + Pydantic validation"),
        ("app/store.py",        "ReviewStore",                "SQLite CRUD, ON CONFLICT upsert"),
        ("app/run_logger.py",   "RunLogger",                  "JSONL per-run metadata + hardware info"),
        ("app/export.py",       "ExportWriter",               "JSON per record · CSV per medication"),
        ("ui/app.py",           "Streamlit UI",               "Review, filter, approve/reject, export"),
    ]

    col_widths = [Inches(2.6), Inches(2.9), Inches(3.8)]
    headers    = ["File", "Component", "Responsibility"]
    hcolors    = [NAVY, NAVY, NAVY]
    start_x    = Inches(0.35)
    start_y    = Inches(1.25)
    row_h      = Inches(0.57)

    # Header row
    x = start_x
    for j, (hdr, w, c) in enumerate(zip(headers, col_widths, hcolors)):
        rect(slide, x, start_y, w, row_h, c)
        txt(slide, hdr, x + Inches(0.08), start_y + Inches(0.1), w - Inches(0.1), row_h - Inches(0.1),
            size=13, bold=True, color=WHITE)
        x += w

    # Data rows
    for i, (file, comp, resp) in enumerate(components):
        y = start_y + (i + 1) * row_h
        bg = WHITE if i % 2 == 0 else LIGHT_GRAY
        x = start_x
        for val, w in zip([file, comp, resp], col_widths):
            rect(slide, x, y, w, row_h, bg)
            color = TEAL if w == col_widths[0] else DARK_GRAY
            txt(slide, val, x + Inches(0.08), y + Inches(0.08),
                w - Inches(0.1), row_h - Inches(0.08),
                size=11, color=color, bold=(w == col_widths[0]))
            x += w

    # Right margin note
    txt(
        slide,
        "Every component sits behind\nan interface. Swap one file\n— the rest stays the same.",
        Inches(9.75), Inches(2.0), Inches(3.2), Inches(1.4),
        size=13, color=MID_GRAY, italic=True, wrap=True,
    )

    slide_number(slide, 6)


def slide_dataflow(prs):
    slide = blank_slide(prs)
    rect(slide, 0, 0, SLIDE_W, SLIDE_H, WHITE)
    content_header(slide, "Data Flow")

    steps = [
        ("1", "Prescription File\n(.txt / image)",       Inches(0.4),   NAVY),
        ("2", "DocumentIngestion\nProvider",              Inches(1.85),  NAVY),
        ("3", "ImagePreprocessor\n+ ocr_image()",        Inches(3.3),   TEAL),
        ("4", "render_extraction\n_prompt()",            Inches(4.75),  NAVY),
        ("5", "MedGemmaProvider\n(Mock / Google)",       Inches(6.2),   NAVY),
        ("6", "parse_extraction\n_response()",           Inches(7.65),  NAVY),
        ("7", "PrescriptionRecord\n(Pydantic)",          Inches(9.1),   NAVY),
    ]

    bw = Inches(1.32)
    by = Inches(1.8)
    bh = Inches(1.55)

    for num, label, x, col in steps:
        rect(slide, x, by, bw, bh, col)
        txt(slide, num, x + Inches(0.05), by + Inches(0.07), bw - Inches(0.1), Inches(0.4),
            size=20, bold=True, color=TEAL if col == NAVY else WHITE, align=PP_ALIGN.CENTER)
        txt(slide, label, x + Inches(0.05), by + Inches(0.5), bw - Inches(0.1), Inches(0.9),
            size=11, color=WHITE, align=PP_ALIGN.CENTER)

    # Arrows between boxes
    for i in range(len(steps) - 1):
        ax = steps[i][2] + bw + Inches(0.04)
        txt(slide, "→", ax, by + Inches(0.55), Inches(0.25), Inches(0.45),
            size=16, bold=True, color=TEAL, align=PP_ALIGN.CENTER)

    # Branch from step 7
    txt(slide, "Save", Inches(10.5), Inches(2.15), Inches(0.8), Inches(0.35),
        size=11, color=NAVY, bold=True)
    txt(slide, "Log", Inches(10.5), Inches(2.65), Inches(0.8), Inches(0.35),
        size=11, color=NAVY, bold=True)

    branch_targets = [
        ("ReviewStore → data/reviews.db\n(SQLite upsert)",       Inches(3.8), Inches(5.2)),
        ("RunLogger → data/run_log.jsonl\n(per-run metadata)",   Inches(3.8), Inches(6.05)),
    ]
    for label, lx, ly in branch_targets:
        rect(slide, lx, ly, Inches(5.6), Inches(0.7), LIGHT_GRAY)
        txt(slide, label, lx + Inches(0.1), ly + Inches(0.08),
            Inches(5.4), Inches(0.6), size=12, color=DARK_GRAY)

    # Reviewer UI row
    ui_boxes = [
        ("Streamlit UI\nReviewer", NAVY),
        ("Approve /\nEdit / Reject", TEAL),
        ("ExportWriter\nJSON + CSV", NAVY),
    ]
    uy = Inches(3.75)
    ux = Inches(0.35)
    ubw = Inches(3.8)
    ubh = Inches(0.95)
    ugap = Inches(0.3)

    for label, col in ui_boxes:
        rect(slide, ux, uy, ubw, ubh, col)
        txt(slide, label, ux + Inches(0.1), uy + Inches(0.1),
            ubw - Inches(0.2), ubh - Inches(0.1),
            size=14, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
        ux += ubw + ugap

    txt(slide, "→", Inches(4.15), uy + Inches(0.28), Inches(0.28), Inches(0.4),
        size=16, bold=True, color=TEAL, align=PP_ALIGN.CENTER)
    txt(slide, "→", Inches(8.28), uy + Inches(0.28), Inches(0.28), Inches(0.4),
        size=16, bold=True, color=TEAL, align=PP_ALIGN.CENTER)

    slide_number(slide, 7)


def slide_ocr(prs):
    slide = blank_slide(prs)
    rect(slide, 0, 0, SLIDE_W, SLIDE_H, WHITE)
    content_header(slide, "OCR Pipeline — Image to Text")

    steps = [
        ("1", "Grayscale +\nScale to 2400px",
         "Long-side upscale only.\nBelow ~150 dpi Tesseract accuracy drops sharply."),
        ("2", "MedianFilter(3)\nDenoise",
         "Removes salt-and-pepper noise from phone-camera photos before sharpening."),
        ("3", "UnsharpMask\nSharpen edges",
         "Radius=2, percent=150, threshold=3. Recovers thin pen strokes lost to noise."),
        ("4", "Otsu Adaptive\nBinarisation",
         "Computes optimal threshold from image histogram via numpy.\nOutperforms fixed threshold on uneven lighting."),
        ("5", "Tesseract\nPSM 6 → 4 → 3",
         "Three page-segmentation modes tried in order.\nLongest result kept. OEM 1 (LSTM) preferred; OEM 3 as fallback."),
        ("6", "Clean &\nReturn text",
         "Drop lines < 2 chars or pure-symbol noise.\nPass OCR text to the prompt template."),
    ]

    bw = Inches(1.9)
    bh = Inches(2.35)
    by = Inches(1.35)
    bx = Inches(0.35)
    gap = Inches(0.26)

    for i, (num, title, desc) in enumerate(steps):
        x = bx + i * (bw + gap)
        rect(slide, x, by, bw, bh, LIGHT_GRAY)
        rect(slide, x, by, bw, Inches(0.72), TEAL)
        txt(slide, num, x + Inches(0.1), by + Inches(0.07), Inches(0.4), Inches(0.55),
            size=24, bold=True, color=WHITE)
        txt(slide, title, x + Inches(0.5), by + Inches(0.1), bw - Inches(0.55), Inches(0.55),
            size=12, bold=True, color=WHITE)
        txt(slide, desc, x + Inches(0.1), by + Inches(0.8), bw - Inches(0.2), Inches(1.45),
            size=11, color=DARK_GRAY, wrap=True)

        if i < len(steps) - 1:
            ax = x + bw + Inches(0.02)
            txt(slide, "→", ax, by + Inches(0.9), gap + Inches(0.1), Inches(0.4),
                size=16, bold=True, color=NAVY, align=PP_ALIGN.CENTER)

    # Known limitations note
    rect(slide, Inches(0.35), Inches(4.0), SLIDE_W - Inches(0.7), Inches(1.0), RGBColor(0xFF, 0xF3, 0xCD))
    txt(
        slide,
        "⚠  Known limitation:  Tesseract cannot read cursive/handwritten prescriptions regardless of pipeline tuning. "
        "Fixtures p04–p06 (real handwritten scans) return all-null extractions. "
        "A vision-capable LLM (e.g. real MedGemma) is required for handwritten inputs.",
        Inches(0.5), Inches(4.08), SLIDE_W - Inches(1.0), Inches(0.85),
        size=12, color=AMBER, wrap=True,
    )

    slide_number(slide, 8)


def slide_techstack(prs):
    slide = blank_slide(prs)
    rect(slide, 0, 0, SLIDE_W, SLIDE_H, WHITE)
    content_header(slide, "Tech Stack")

    layers = [
        ("Language & Runtime",       "Python 3.11+",                   "Core language"),
        ("Schema / Validation",      "Pydantic v2",                    "BaseModel, model_validate(), model_dump_json()"),
        ("Persistence",              "SQLite (stdlib sqlite3)",         "ON CONFLICT upsert, per-call connections, uuid5 record IDs"),
        ("Reviewer UI",              "Streamlit 1.35+",                 "Sidebar filters, image preview, approve/edit/reject, download"),
        ("Image Handling",           "Pillow (PIL) 10+",               "Resize, contrast, denoise, sharpen, binarise, PNG generation"),
        ("OCR Engine",               "Tesseract 5 via pytesseract",    "PSM 6/4/3, OEM 1/3, page-segmentation tuning"),
        ("Adaptive Binarisation",    "numpy",                          "Otsu's method — optimal threshold from image histogram"),
        ("AI Inference (free)",      "google-genai — genai.Client",    "Gemma 4 31B-IT via Google AI Studio, 503 auto-retry"),
        ("Testing",                  "pytest 8+",                      "83 tests across 11 modules, no network calls in CI"),
        ("CLI",                      "argparse (stdlib)",              "run_pipeline.py — flags for provider, template, export paths"),
        ("Hot-reload",               ".streamlit/config.toml",         "fileWatcherType = auto — picks up code changes without restart"),
        ("Secrets",                  "python-dotenv",                  ".env file loaded at startup, excluded from git"),
    ]

    col_widths = [Inches(2.4), Inches(2.8), Inches(7.6)]
    headers    = ["Layer", "Technology", "Notes"]
    start_x    = Inches(0.2)
    start_y    = Inches(1.25)
    row_h      = Inches(0.46)

    x = start_x
    for hdr, w in zip(headers, col_widths):
        rect(slide, x, start_y, w, row_h, NAVY)
        txt(slide, hdr, x + Inches(0.08), start_y + Inches(0.08), w, row_h,
            size=13, bold=True, color=WHITE)
        x += w

    for i, (layer, tech, notes) in enumerate(layers):
        y = start_y + (i + 1) * row_h
        bg = WHITE if i % 2 == 0 else LIGHT_GRAY
        x = start_x
        for val, w, col in zip([layer, tech, notes], col_widths,
                                [TEAL, DARK_GRAY, MID_GRAY]):
            rect(slide, x, y, w, row_h, bg)
            txt(slide, val, x + Inches(0.08), y + Inches(0.06),
                w - Inches(0.1), row_h - Inches(0.06),
                size=11, color=col, bold=(col == TEAL))
            x += w

    slide_number(slide, 9)


def slide_schema(prs):
    slide = blank_slide(prs)
    rect(slide, 0, 0, SLIDE_W, SLIDE_H, WHITE)
    content_header(slide, "Extraction Schema — Pydantic v2")

    # PrescriptionExtraction
    rect(slide, Inches(0.35), Inches(1.25), Inches(4.5), Inches(4.8), LIGHT_GRAY)
    txt(slide, "PrescriptionExtraction", Inches(0.45), Inches(1.3), Inches(4.3), Inches(0.45),
        size=14, bold=True, color=NAVY)
    divider(slide, Inches(1.77), TEAL, 1)
    fields = [
        ("hospital_name",    "str | None"),
        ("hospital_address", "str | None"),
        ("patient_name",     "str | None"),
        ("patient_age",      "str | None  ← new"),
        ("prescriber_name",  "str | None"),
        ("prescription_date","str | None  YYYY-MM-DD"),
        ("medications",      "list[MedicationItem]"),
    ]
    for i, (name, typ) in enumerate(fields):
        y = Inches(1.83 + i * 0.52)
        txt(slide, name, Inches(0.5), y, Inches(2.0), Inches(0.45),
            size=12, color=TEAL, bold=True)
        txt(slide, typ, Inches(2.55), y, Inches(2.2), Inches(0.45),
            size=11, color=MID_GRAY)

    # MedicationItem
    rect(slide, Inches(5.1), Inches(1.25), Inches(4.5), Inches(5.1), LIGHT_GRAY)
    txt(slide, "MedicationItem", Inches(5.2), Inches(1.3), Inches(4.3), Inches(0.45),
        size=14, bold=True, color=NAVY)
    divider(slide, Inches(1.77), TEAL, 1)
    med_fields = [
        ("medication_name",      "str | None"),
        ("dosage",               "str | None"),
        ("unit",                 "str | None  mg · mcg · ml · IU"),
        ("frequency",            "str | None  OD · BD · TDS"),
        ("route",                "str | None  oral · inhaler"),
        ("duration",             "str | None  e.g. 30 days"),
        ("special_instructions", "str | None"),
        ("uncertainty_notes",    "str | None  ← surfaced for review"),
    ]
    for i, (name, typ) in enumerate(med_fields):
        y = Inches(1.83 + i * 0.52)
        txt(slide, name, Inches(5.2), y, Inches(2.15), Inches(0.45),
            size=12, color=TEAL, bold=True)
        txt(slide, typ, Inches(7.4), y, Inches(2.1), Inches(0.45),
            size=11, color=MID_GRAY)

    # Review & metadata mini boxes
    rect(slide, Inches(9.8), Inches(1.25), Inches(3.3), Inches(2.25), LIGHT_GRAY)
    txt(slide, "ReviewInfo", Inches(9.9), Inches(1.3), Inches(3.1), Inches(0.42),
        size=13, bold=True, color=NAVY)
    for i, (n, t) in enumerate([("status","pending|approved|edited|rejected"),
                                  ("reviewer_notes","str | None"),
                                  ("reviewed_at","datetime | None")]):
        txt(slide, n, Inches(9.9), Inches(1.78 + i * 0.52), Inches(1.5), Inches(0.45),
            size=11, color=TEAL, bold=True)
        txt(slide, t, Inches(11.4), Inches(1.78 + i * 0.52), Inches(1.6), Inches(0.45),
            size=10, color=MID_GRAY)

    rect(slide, Inches(9.8), Inches(3.65), Inches(3.3), Inches(2.4), LIGHT_GRAY)
    txt(slide, "RunMetadata", Inches(9.9), Inches(3.7), Inches(3.1), Inches(0.42),
        size=13, bold=True, color=NAVY)
    for i, (n, t) in enumerate([("model_name","str"),
                                  ("model_version","str | None"),
                                  ("runtime","mock|local|hosted"),
                                  ("latency_ms","float | None"),
                                  ("parse_success","bool | None")]):
        txt(slide, n, Inches(9.9), Inches(4.18 + i * 0.42), Inches(1.5), Inches(0.38),
            size=10, color=TEAL, bold=True)
        txt(slide, t, Inches(11.4), Inches(4.18 + i * 0.42), Inches(1.6), Inches(0.38),
            size=10, color=MID_GRAY)

    slide_number(slide, 10)


def slide_providers(prs):
    slide = blank_slide(prs)
    rect(slide, 0, 0, SLIDE_W, SLIDE_H, WHITE)
    content_header(slide, "Inference Providers — Swappable ABC")

    # ABC definition box
    rect(slide, Inches(0.35), Inches(1.25), Inches(5.8), Inches(1.6), LIGHT_GRAY)
    txt(slide, "MedGemmaProvider  (ABC — app/providers/base.py)",
        Inches(0.5), Inches(1.3), Inches(5.5), Inches(0.42),
        size=13, bold=True, color=NAVY)
    code = "class MedGemmaProvider(ABC):\n    runtime: RuntimeMode\n    def run(self, prompt: str,\n            image: Image | None) -> MedGemmaResponse: ..."
    txt(slide, code, Inches(0.5), Inches(1.75), Inches(5.5), Inches(1.0),
        size=12, color=TEAL)

    # Provider cards
    cards = [
        (
            "MockMedGemmaProvider",
            "mock",
            "Always works — no model or credentials needed",
            [
                "Regex-based extraction from OCR text",
                "Handles Indian Rx formats: Name:, Age:, (1) numbering",
                "Supports 60/M age shorthand, DD/MM/YY dates",
                "OCR misread variants: De. Dn. dy. → Dr.",
                "DD > 12 auto-detected as DD/MM/YYYY",
                "Use for dev, CI, smoke tests",
            ],
            GREEN,
        ),
        (
            "GoogleGemmaProvider",
            "hosted",
            "Gemma 4 31B-IT via Google AI Studio (free API key)",
            [
                "Uses google-genai genai.Client",
                "Text-only by default; supports_vision=True for images",
                "Auto-retries 503 — up to 3× with 15s delay",
                "Change MODEL_ID to switch to real MedGemma",
                "Get free key at aistudio.google.com",
                "No GPU or subscription required",
            ],
            TEAL,
        ),
        (
            "Custom Provider",
            "any runtime",
            "Implement the ABC — no other changes needed",
            [
                "One method: run(prompt, image) → MedGemmaResponse",
                "Set runtime = RuntimeMode.hosted / local",
                "Works with Azure ML, Vertex AI, local HF model",
                "Pass to Pipeline(provider=MyProvider(), store=store)",
                "Pipeline, parser, UI, tests unchanged",
                "See docs/README.md Section 6 for code example",
            ],
            AMBER,
        ),
    ]

    cx = Inches(0.35)
    for title, runtime, subtitle, bullets, col in cards:
        rect(slide, cx, Inches(3.1), Inches(4.1), Inches(3.95), LIGHT_GRAY)
        rect(slide, cx, Inches(3.1), Inches(4.1), Inches(0.82), col)
        txt(slide, title, cx + Inches(0.12), Inches(3.15), Inches(3.85), Inches(0.42),
            size=14, bold=True, color=WHITE)
        txt(slide, f"runtime: {runtime}", cx + Inches(0.12), Inches(3.6), Inches(3.85), Inches(0.28),
            size=11, color=WHITE, italic=True)
        txt(slide, subtitle, cx + Inches(0.12), Inches(4.0), Inches(3.85), Inches(0.42),
            size=11, color=DARK_GRAY, italic=True)
        add_bullet_box(slide, bullets,
                       cx + Inches(0.08), Inches(4.45),
                       Inches(3.95), Inches(2.5),
                       size=11, color=DARK_GRAY, bullet_color=col)
        cx += Inches(4.3)

    slide_number(slide, 11)


def slide_ui(prs):
    slide = blank_slide(prs)
    rect(slide, 0, 0, SLIDE_W, SLIDE_H, WHITE)
    content_header(slide, "Reviewer UI — Streamlit")

    # Sidebar mock
    rect(slide, Inches(0.35), Inches(1.25), Inches(2.9), Inches(5.9), NAVY)
    txt(slide, "💊 MedGemma Review", Inches(0.45), Inches(1.3), Inches(2.7), Inches(0.45),
        size=13, bold=True, color=WHITE)
    sidebar_items = [
        "─────────────────",
        "📂 Input folder:",
        "  fixtures/images ▾",
        "",
        "▶ Run Pipeline",
        "─────────────────",
        "Filter by status:",
        "  All ▾",
        "",
        "Filter by file type:",
        "  All ▾",
        "─────────────────",
        "24 records",
        "",
        "🟡  sample_prescription_01",
        "🟡  sample_prescription_10",
        "🟢  sample_prescription_11",
        "🔵  sample_prescription_12",
        "🔴  sample_prescription_13",
        "⋮",
    ]
    for i, line in enumerate(sidebar_items):
        txt(slide, line, Inches(0.48), Inches(1.8 + i * 0.28), Inches(2.65), Inches(0.28),
            size=10, color=RGBColor(0xB0, 0xD4, 0xE8))

    # Main area
    rect(slide, Inches(3.35), Inches(1.25), Inches(9.65), Inches(5.9), LIGHT_GRAY)

    # Left col — source
    rect(slide, Inches(3.45), Inches(1.35), Inches(4.55), Inches(5.7), WHITE)
    txt(slide, "Source Prescription", Inches(3.55), Inches(1.4), Inches(4.3), Inches(0.38),
        size=13, bold=True, color=NAVY)
    rect(slide, Inches(3.55), Inches(1.82), Inches(4.2), Inches(3.0), LIGHT_GRAY)
    txt(slide, "[Prescription Image\nor Text Preview]",
        Inches(3.6), Inches(2.9), Inches(4.1), Inches(0.8),
        size=13, color=MID_GRAY, align=PP_ALIGN.CENTER)

    # Right col — extracted
    rect(slide, Inches(8.1), Inches(1.35), Inches(4.75), Inches(5.7), WHITE)
    txt(slide, "Extracted Fields  |  Raw JSON  |  Run Metadata",
        Inches(8.2), Inches(1.4), Inches(4.5), Inches(0.38),
        size=11, bold=True, color=NAVY)
    divider(slide, Inches(1.82), TEAL, 1)

    extracted = [
        ("Hospital:", "Apollo Hospitals"),
        ("Address:", "154/11 Bannerghatta Road..."),
        ("Patient:", "Arjun Mehta"),
        ("Age:", "38"),
        ("Prescriber:", "Dr. P. Sharma"),
        ("Date:", "2024-06-15"),
    ]
    for i, (label, val) in enumerate(extracted):
        y = Inches(1.9 + i * 0.38)
        txt(slide, label, Inches(8.2), y, Inches(1.3), Inches(0.35),
            size=11, bold=True, color=DARK_GRAY)
        txt(slide, val, Inches(9.55), y, Inches(3.2), Inches(0.35),
            size=11, color=MID_GRAY)

    txt(slide, "▼ Amlodipine — 5 mg  OD  30 days",
        Inches(8.2), Inches(4.25), Inches(4.4), Inches(0.35),
        size=11, color=DARK_GRAY)

    # Review actions
    rect(slide, Inches(8.2), Inches(4.72), Inches(1.4), Inches(0.45), GREEN)
    txt(slide, "✅ Approve", Inches(8.22), Inches(4.77), Inches(1.35), Inches(0.35),
        size=11, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    rect(slide, Inches(9.72), Inches(4.72), Inches(1.4), Inches(0.45), TEAL)
    txt(slide, "✏ Edit", Inches(9.74), Inches(4.77), Inches(1.35), Inches(0.35),
        size=11, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    rect(slide, Inches(11.24), Inches(4.72), Inches(1.4), Inches(0.45), RED)
    txt(slide, "❌ Reject", Inches(11.26), Inches(4.77), Inches(1.35), Inches(0.35),
        size=11, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

    slide_number(slide, 12)


def slide_results(prs):
    slide = blank_slide(prs)
    rect(slide, 0, 0, SLIDE_W, SLIDE_H, WHITE)
    content_header(slide, "Sample Results — 21 Fixture Images")

    # Results table
    headers = ["Image", "Hospital", "Patient", "Age", "Prescriber", "Meds", "Date"]
    col_w   = [Inches(2.0), Inches(2.4), Inches(1.8), Inches(0.7), Inches(2.0), Inches(0.7), Inches(1.5)]
    rows = [
        ["p04–p06 (handwritten)", "—", "—", "—", "—", "—", "Tesseract cannot read cursive"],
        ["p07 City Care",  "✅", "Partial", "✅ 52", "✅ Dr. Anil Kumar", "2", "—"],
        ["p08 Sri Sai",    "✅", "Partial", "—",     "✅ Dr. N. Prakash", "2", "—"],
        ["p10 Apollo",     "✅", "✅ Arjun Mehta",    "✅ 38", "✅ Dr. P. Sharma",        "3", "✅ 2024-06-15"],
        ["p11 Narayana",   "✅", "✅ Lakshmi Devi",   "✅ 62", "✅ Dr. S. Kumar",          "4", "✅ 2024-06-20"],
        ["p12 Cloudnine",  "✅", "✅ Priya Nair",     "✅ 29", "✅ Dr. R. Gupta",          "3", "✅ 2024-06-10"],
        ["p14 Fortis",     "✅", "—",                "✅ 45", "✅ Dr. M. Reddy",          "3", "✅"],
        ["p17 Sakra World","✅", "—",                "✅ 27", "✅ Dr. S. Rao",            "3", "✅"],
        ["p21 Jayadeva",   "✅", "—",                "✅ 72", "✅ Dr. B. Venkatesh",      "6", "✅"],
    ]

    row_h  = Inches(0.48)
    start_x = Inches(0.2)
    start_y = Inches(1.25)

    x = start_x
    for hdr, w in zip(headers, col_w):
        rect(slide, x, start_y, w, row_h, NAVY)
        txt(slide, hdr, x + Inches(0.05), start_y + Inches(0.07), w - Inches(0.05), row_h,
            size=12, bold=True, color=WHITE)
        x += w

    for i, row in enumerate(rows):
        y = start_y + (i + 1) * row_h
        bg = RGBColor(0xFF, 0xF3, 0xCD) if "handwritten" in row[0] else (WHITE if i % 2 == 0 else LIGHT_GRAY)
        x = start_x
        for val, w in zip(row, col_w):
            rect(slide, x, y, w, row_h, bg)
            color = RED if val == "—" else (GREEN if "✅" in val else DARK_GRAY)
            txt(slide, val, x + Inches(0.05), y + Inches(0.07), w - Inches(0.05), row_h - Inches(0.05),
                size=10, color=color)
            x += w

    # Summary stats
    stats = [
        ("12", "Pillow-generated\nimages (p10–p21)"),
        ("~90%", "fields extracted\non printed inputs"),
        ("0%", "handwritten\n(OCR limitation)"),
        ("100%", "parse_success\n(all runs)"),
        ("83", "tests passing"),
    ]
    sx = Inches(0.2)
    sy = Inches(6.3)
    sw = Inches(2.45)   # 0.2 + 5*2.45 + 4*0.12 = 12.93" — fits within 13.33"

    for val, label in stats:
        rect(slide, sx, sy, sw, Inches(0.95), LIGHT_GRAY)
        txt(slide, val, sx + Inches(0.05), sy + Inches(0.05), Inches(0.9), Inches(0.5),
            size=22, bold=True, color=NAVY)
        txt(slide, label, sx + Inches(0.95), sy + Inches(0.1), sw - Inches(1.0), Inches(0.75),
            size=11, color=MID_GRAY, wrap=True)
        sx += sw + Inches(0.12)

    slide_number(slide, 13)


def slide_limitations(prs):
    slide = blank_slide(prs)
    rect(slide, 0, 0, SLIDE_W, SLIDE_H, WHITE)
    content_header(slide, "Limitations & Safety")

    left_items = [
        ("🚫  Not a clinical tool",
         "All outputs are draft extractions for human review only.\nNot medical advice. Requires qualified clinical verification before use."),
        ("🖊  Handwritten prescriptions",
         "Tesseract cannot read cursive handwriting. Fixtures p04–p06 demonstrate\nthis. A vision LLM (real MedGemma) is required."),
        ("📷  OCR accuracy on scans",
         "Low-resolution, rotated, or poorly lit images degrade Tesseract output.\nOtsu + multi-PSM mitigate many cases but cannot fix fundamentally bad scans."),
        ("🤖  Mock provider = regex only",
         "MockMedGemmaProvider has no medical understanding.\nIt works on clean printed text but fails on any ambiguous or noisy input."),
    ]

    right_items = [
        ("🔒  No real data",
         "Repository must not contain real prescriptions, patient data, or PHI.\n.gitignore covers data/, fixtures/real/, fixtures/private/."),
        ("⚙  Known failure cases",
         "No JSON in output → empty extraction, parse_success=false\nStale Streamlit DB → stop Streamlit before deleting reviews.db\nGoogle 503 → auto-retried 3× with 15s delay"),
        ("📊  Extraction gaps",
         "patient_age: OCR reads '55' as 'SS' (no digits) → null\nDate: DD/MM/YYYY auto-detected only when day > 12\nPrescriber: OCR variants handled by d[yrneo] pattern"),
        ("🔮  Real MedGemma not yet connected",
         "google/medgemma-4b-it on HuggingFace requires HF PRO or local GPU.\nPython ≤ 3.12 recommended (segfault risk on 3.14 + CPU PyTorch)."),
    ]

    for i, (title, body) in enumerate(left_items):
        y = Inches(1.3 + i * 1.48)
        rect(slide, Inches(0.35), y, Inches(6.3), Inches(1.38), LIGHT_GRAY)
        rect(slide, Inches(0.35), y, Inches(0.1), Inches(1.38), RED)
        txt(slide, title, Inches(0.55), y + Inches(0.1), Inches(6.0), Inches(0.38),
            size=13, bold=True, color=DARK_GRAY)
        txt(slide, body, Inches(0.55), y + Inches(0.52), Inches(5.9), Inches(0.8),
            size=11, color=MID_GRAY, wrap=True)

    for i, (title, body) in enumerate(right_items):
        y = Inches(1.3 + i * 1.48)
        rect(slide, Inches(6.85), y, Inches(6.3), Inches(1.38), LIGHT_GRAY)
        rect(slide, Inches(6.85), y, Inches(0.1), Inches(1.38), AMBER)
        txt(slide, title, Inches(7.05), y + Inches(0.1), Inches(6.0), Inches(0.38),
            size=13, bold=True, color=DARK_GRAY)
        txt(slide, body, Inches(7.05), y + Inches(0.52), Inches(5.9), Inches(0.8),
            size=11, color=MID_GRAY, wrap=True)

    slide_number(slide, 14)


def slide_azure(prs):
    slide = blank_slide(prs)
    rect(slide, 0, 0, SLIDE_W, SLIDE_H, WHITE)
    content_header(slide, "Azure Integration Roadmap")

    txt(
        slide,
        "Every adapter boundary maps to a managed Azure service. Swap one file — the pipeline, schema, UI and tests are unchanged.",
        Inches(0.4), Inches(1.2), SLIDE_W - Inches(0.8), Inches(0.55),
        size=15, color=MID_GRAY, italic=True,
    )

    swaps = [
        ("📂 DocumentIngestionProvider", "app/ingestion.py",
         "Local folder scan",
         "Azure Blob Storage trigger\nService Bus / Queue Storage"),
        ("🔬 ocr_image()",               "app/preprocessor.py",
         "Pillow + Tesseract (Otsu)",
         "Azure Document Intelligence\nprebuilt-read (handles handwriting)"),
        ("🤖 MedGemmaProvider",          "app/providers/",
         "Mock / Google AI Studio",
         "Azure ML endpoint\nAzure AI Foundry / Vertex AI"),
        ("💾 ReviewStore",               "app/store.py",
         "SQLite",
         "Azure Cosmos DB\nAzure SQL Database / PostgreSQL"),
        ("📤 ExportWriter",              "app/export.py",
         "Local JSON / CSV",
         "Azure Blob output binding\nEvent Hub for downstream consumers"),
        ("⚙ Orchestration",             "app/pipeline.py",
         "Single process, synchronous",
         "Azure Durable Functions\nfan-out over blob container"),
        ("📊 Observability",             "app/run_logger.py",
         "JSONL file",
         "Azure Monitor\nApplication Insights"),
    ]

    col_w = [Inches(2.3), Inches(2.0), Inches(2.5), Inches(3.3)]
    headers = ["Adapter", "File", "Current", "Azure Swap-in"]
    start_x = Inches(0.3)
    start_y = Inches(1.85)
    row_h   = Inches(0.68)

    x = start_x
    for hdr, w in zip(headers, col_w):
        rect(slide, x, start_y, w, row_h - Inches(0.05), NAVY)
        txt(slide, hdr, x + Inches(0.08), start_y + Inches(0.1), w - Inches(0.1), row_h,
            size=13, bold=True, color=WHITE)
        x += w

    for i, (adapter, file, current, azure) in enumerate(swaps):
        y = start_y + (i + 1) * row_h
        bg = WHITE if i % 2 == 0 else LIGHT_GRAY
        x = start_x
        for val, w, col in zip([adapter, file, current, azure], col_w,
                                [NAVY, TEAL, DARK_GRAY, GREEN]):
            rect(slide, x, y, w, row_h, bg)
            txt(slide, val, x + Inches(0.08), y + Inches(0.06),
                w - Inches(0.1), row_h - Inches(0.08),
                size=11, color=col, bold=(col in [NAVY, GREEN]))
            x += w

    slide_number(slide, 15)


def slide_thankyou(prs):
    slide = blank_slide(prs)
    rect(slide, 0, 0, SLIDE_W, SLIDE_H, NAVY)
    rect(slide, 0, 0, Inches(0.3), SLIDE_H, TEAL)
    rect(slide, 0, SLIDE_H - Inches(1.2), SLIDE_W, Inches(1.2), TEAL)

    txt(slide, "Thank You", Inches(0.5), Inches(1.8), SLIDE_W - Inches(1), Inches(1.2),
        size=52, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

    txt(slide, "Questions & Discussion",
        Inches(0.5), Inches(3.1), SLIDE_W - Inches(1), Inches(0.7),
        size=26, color=RGBColor(0xB0, 0xD4, 0xE8), align=PP_ALIGN.CENTER)

    links = [
        "📁  fixtures/   — 3 text + 21 synthetic prescription images",
        "🧪  tests/      — 83 pytest tests across 11 modules",
        "📖  docs/README.md — full technical documentation",
        "📊  docs/SPEC.md   — original scenario specification",
        "🚀  streamlit run ui/app.py — launch the reviewer UI",
    ]
    for i, line in enumerate(links):
        # start=4.0" spacing=0.44" → last link ends at 6.26", safely above teal footer at 6.30"
        txt(slide, line, Inches(2.5), Inches(4.0 + i * 0.44), Inches(9), Inches(0.5),
            size=14, color=RGBColor(0xB0, 0xD4, 0xE8))

    txt(
        slide,
        "⚠  Not a clinical tool — all outputs are draft extractions requiring qualified human review",
        Inches(0.5), SLIDE_H - Inches(1.0), SLIDE_W - Inches(1.0), Inches(0.45),
        size=12, color=WHITE, align=PP_ALIGN.CENTER,
    )


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    prs = new_prs()

    slide_title(prs)         # 1
    slide_agenda(prs)        # 2
    slide_problem(prs)       # 3
    slide_what_we_built(prs) # 4
    slide_features(prs)      # 5
    slide_architecture(prs)  # 6
    slide_dataflow(prs)      # 7
    slide_ocr(prs)           # 8
    slide_techstack(prs)     # 9
    slide_schema(prs)        # 10
    slide_providers(prs)     # 11
    slide_ui(prs)            # 12
    slide_results(prs)       # 13
    slide_limitations(prs)   # 14
    slide_azure(prs)         # 15
    slide_thankyou(prs)      # 16

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PATH))
    print(f"Saved → {OUT_PATH}  ({len(prs.slides)} slides)")


if __name__ == "__main__":
    main()
