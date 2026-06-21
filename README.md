# MedGemma Prescription Review

A local-first prototype for evaluating LLMs on prescription understanding — structured field extraction, human-in-the-loop review, and swappable model backends, all in one runnable pipeline.

> **Not a clinical tool.** All outputs are draft extractions for human review only and must not be acted upon without qualified clinical verification.

---

## Table of Contents

- [What it does](#what-it-does)
- [Tech stack](#tech-stack)
- [Features](#features)
- [Architecture & data flow](#architecture--data-flow)
- [File structure](#file-structure)
- [Setup](#setup)
- [Running the project](#running-the-project)
- [Inference providers](#inference-providers)
- [Output schema](#output-schema)
- [Export formats](#export-formats)
- [Prompt templates](#prompt-templates)
- [Run metadata](#run-metadata)
- [Tests](#tests)
- [Limitations & safety](#limitations--safety)
- [Scaling & Azure integration](#scaling--azure-integration)

---

## What it does

1. Ingests prescription files (`.txt`, `.png`, `.jpg`, and other image formats) from a local folder
2. Preprocesses images — resize, denoise, sharpen, Otsu binarisation, multi-PSM Tesseract OCR
3. Renders a structured extraction prompt and calls a configurable LLM backend
4. Parses the raw model output into a validated Pydantic schema
5. Saves each record to SQLite with a deterministic ID (upsert on re-run — no duplicates)
6. Presents records in a Streamlit UI where a human reviewer can approve, edit, or reject
7. Exports reviewed records as JSON or CSV
8. Logs per-run metadata (model, latency, hardware, parse success) to JSONL

---

## Tech stack

| Layer | Technology |
|---|---|
| Language | Python 3.11+ |
| Schema / validation | Pydantic v2 |
| Persistence | SQLite (`app/store.py`) — per-call connections, `ON CONFLICT` upsert |
| Reviewer UI | Streamlit |
| Image handling | Pillow (PIL) — resize, contrast, denoise, sharpen, binarise |
| OCR | Tesseract 5 via `pytesseract` — PSM 6/4/3, OEM 1/3, Otsu threshold |
| Adaptive binarisation | numpy — Otsu's method from image histogram |
| Google AI Studio | `google-genai` — `genai.Client` API, configurable Gemma model |
| Testing | pytest 8+ |
| CLI | `argparse` (`run_pipeline.py`) |

---

## Features

### Ingestion
- Folder-based ingestion of mixed text and image prescriptions
- Supported extensions: `.txt`, `.png`, `.jpg`, `.jpeg`, `.tiff`, `.bmp`
- Skips unreadable files with a warning — does not abort the batch

### Image preprocessing & OCR pipeline
- Resize to max 1024×1280 for model input; separately scale to 2400px long side for OCR
- Auto-contrast, contrast ×1.3, brightness ×1.1
- OCR path: grayscale → `MedianFilter` (denoise) → `UnsharpMask` (sharpen) → Otsu adaptive binarisation → Tesseract PSM 6, 4, 3 (keep longest result)
- Otsu's threshold computed from image histogram via numpy — outperforms a fixed threshold on photos with uneven or low lighting

### Two inference providers (both behind one swappable ABC)

| Provider | CLI flag | Status | Notes |
|---|---|---|---|
| `MockMedGemmaProvider` | `--provider mock` | Always works | Regex-based extraction, no model or credentials needed |
| `GoogleGemmaProvider` | `--provider google` | Free, working | Configurable Gemma model via Google AI Studio; MedGemma substitute |

### Structured extraction (Pydantic schema)
- `hospital_name`, `hospital_address`
- `patient_name`, `patient_age`, `prescriber_name`, `prescription_date`
- Per-medication: `medication_name`, `dosage`, `unit`, `frequency`, `route`, `duration`, `special_instructions`, `uncertainty_notes`

### Reviewer UI (Streamlit)
- Sidebar: choose input folder, choose provider (Mock or Google Gemma), run pipeline, filter by status, filter by file type (Images / Texts / All)
- Provider radio button — switch between Mock (offline, regex) and Google Gemma (AI, needs `GOOGLE_API_KEY`) without touching the terminal
- Per-record two-column layout: source image or text on the left, extracted fields on the right
- Tabs: Extracted Fields | Raw JSON | Run Metadata
- Age field hidden from UI when not extracted (no `null` clutter)
- Actions: Approve / Mark Edited (with notes) / Reject
- Status badges: Pending / Approved / Edited / Rejected
- Download buttons: JSON and CSV export directly from the UI

### Persistence
- SQLite at `data/reviews.db`
- `record_id` is `uuid5(NAMESPACE_URL, file_path)` — deterministic, so re-running upserts in place, no duplicates
- `ON CONFLICT(record_id) DO UPDATE SET` — safe to re-run the pipeline at any time

### Export
- JSON: one object per record, full nested schema
- CSV: one row per medication (record-level fields repeated per row), includes `patient_age`

### Run metadata logging
- Per-record: model name, version, runtime mode, latency (ms), prompt template, parse success
- Hardware snapshot: OS, OS version, Python version, machine architecture, processor
- Appended to `data/run_log.jsonl` for offline comparison across runs

### Prompt templates
- `extraction_v1.txt` — detailed: role + full field list + strict formatting rules + uncertainty guidance
- `extraction_v1_minimal.txt` — terse: bare instruction + JSON shape only
- Drop any `.txt` into `app/prompts/` and pass `--template <name>` — no code changes

### Tests
- 83 pytest tests across 11 modules
- Provider tests verify guard clauses (missing key → `ValueError`) and `runtime` attribute without making network calls

---

## Architecture & data flow

```
Prescription file (.txt / .png / .jpg / ...)
          │
          ▼
DocumentIngestionProvider               app/ingestion.py
  routes by file extension
  .txt  → read UTF-8 text
  image → PIL.Image.open() → convert RGB
          │
          ▼
ImagePreprocessor          (images only) app/preprocessor.py
  resize (max 1024×1280)
  autocontrast, contrast ×1.3, brightness ×1.1
  ┌─ ocr_image() ──────────────────────────────────────┐
  │  1. Grayscale + scale to 2400px long side          │
  │  2. MedianFilter(3) — denoise                      │
  │  3. UnsharpMask(r=2, p=150) — sharpen edges        │
  │  4. Otsu threshold (numpy histogram) — binarise    │
  │  5. Tesseract PSM 6 → PSM 4 → PSM 3, keep longest │
  └────────────────────────────────────────────────────┘
  returns OCR text (or NO_TEXT_PLACEHOLDER if blank)
          │
          ▼
render_extraction_prompt()              app/prompts/__init__.py
  loads .txt template, substitutes $source_text
          │
          ▼
MedGemmaProvider  [swappable ABC]       app/providers/
  ├─ MockMedGemmaProvider       regex extraction, no model
  └─ GoogleGemmaProvider        Gemma model via Google AI Studio (configurable)
          │ MedGemmaResponse(raw_text, latency_ms, model_name, model_version)
          ▼
parse_extraction_response()             app/parser.py
  1. Extract JSON — ```json fence → bare fence → outermost { }
  2. Normalise medications dict → list
  3. PrescriptionExtraction.model_validate() (Pydantic v2)
  never raises — returns ParseResult(success=False, error=...) on failure
          │
          ▼
PrescriptionRecord  (Pydantic)          app/schema.py
  record_id   — uuid5(NAMESPACE_URL, file_path) — deterministic
  extracted   — PrescriptionExtraction
  review      — ReviewInfo (status=pending)
  run_metadata — RunMetadata
          │
          ├──► ReviewStore.save()       app/store.py      → data/reviews.db  (SQLite upsert)
          └──► RunLogger.log()          app/run_logger.py → data/run_log.jsonl

Human reviewer                          ui/app.py  (Streamlit, localhost:8501)
  sidebar: folder picker, Run Pipeline, filter by status, filter by file type
  main: source image/text | extracted fields | raw JSON | run metadata
  actions: Approve / Edit+notes / Reject
          │
          ▼
ExportWriter                            app/export.py
  → JSON  (one object per record)
  → CSV   (one row per medication, record-level fields repeated)
```

---

## File structure

```
medgemma-prescription-review/
│
├── app/
│   ├── __init__.py
│   ├── schema.py            Pydantic models: PrescriptionRecord, PrescriptionExtraction,
│   │                        MedicationItem, ReviewInfo, RunMetadata, ReviewStatus, RuntimeMode
│   ├── pipeline.py          Pipeline orchestrator — ingest → OCR → prompt → infer → parse → save
│   ├── ingestion.py         DocumentIngestionProvider — loads .txt and image files
│   ├── preprocessor.py      ImagePreprocessor (Pillow) + ocr_image() (Tesseract + Otsu)
│   ├── parser.py            parse_extraction_response() — JSON extraction + Pydantic validation
│   ├── store.py             ReviewStore — SQLite CRUD with ON CONFLICT upsert
│   ├── export.py            ExportWriter — JSON and CSV export
│   ├── run_logger.py        RunLogger (JSONL) + get_hardware_info()
│   └── prompts/
│       ├── __init__.py      load_prompt_template(), render_extraction_prompt()
│       ├── extraction_v1.txt          Detailed extraction prompt template
│       └── extraction_v1_minimal.txt  Minimal prompt template
│
├── app/providers/
│   ├── __init__.py              Exports MockMedGemmaProvider, GoogleGemmaProvider
│   ├── base.py                  MedGemmaProvider ABC + MedGemmaResponse dataclass
│   ├── mock_provider.py         MockMedGemmaProvider — regex, no model needed
│   └── google_gemma_provider.py GoogleGemmaProvider — configurable Gemma model via Google AI Studio
│
├── ui/
│   └── app.py                   Streamlit reviewer UI
│
├── fixtures/
│   ├── texts/                   3 synthetic prescription .txt files
│   └── images/                  21 synthetic prescription .png / .jpg files
│                                (p01–p09: handwriting-style, p10–p21: Pillow-generated printed)
│
├── scripts/
│   └── generate_prescription_images.py  Generates p10–p21 via Pillow (no real data)
│
├── tests/                       83 pytest tests (11 modules)
│
├── docs/
│   ├── README.md                Detailed technical documentation
│   └── SPEC.md                  Original scenario specification
│
├── data/                        Runtime output — gitignored
│   ├── reviews.db               SQLite database
│   ├── run_log.jsonl            Per-run metadata (one line per record)
│   └── output.*                 Exported JSON / CSV
│
├── .streamlit/
│   └── config.toml              fileWatcherType = "auto" — hot-reload on code changes
│
├── run_pipeline.py              CLI entry point (argparse)
├── requirements.txt
└── .gitignore
```

---

## Setup

### Prerequisites

- Python 3.11+
- Tesseract OCR 5 (required for image inputs)
- 4 GB RAM minimum (mock mode)

### Install

```bash
git clone <repo-url>
cd medgemma-prescription-review

python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS / Linux

pip install -r requirements.txt
```

### Install Tesseract OCR

**Windows** — download and run the installer, default path `C:\Program Files\Tesseract-OCR\`:

```
https://github.com/tesseract-ocr/tesseract/releases/download/5.5.0/tesseract-ocr-w64-setup-5.5.0.20241111.exe
```

**macOS:**
```bash
brew install tesseract
```

**Linux:**
```bash
sudo apt install tesseract-ocr
```

> If Tesseract is at a non-default path on Windows, update `TESSERACT_PATH` in `app/preprocessor.py`.

### Generate synthetic fixtures

```bash
python scripts/generate_prescription_images.py
```

Creates 12 printed-style prescription PNGs (`sample_prescription_10.png` through `21.png`) in `fixtures/images/`, covering 8 Indian hospital specialties (Neurology, Dermatology, Orthopaedics, Psychiatry, Pulmonology, Endocrinology, Nephrology, Cardiology). No real data used.

---

## Running the project

### CLI pipeline

```bash
# Text inputs — mock provider (no model or credentials needed)
python run_pipeline.py --input fixtures/texts

# Image inputs — requires Tesseract
python run_pipeline.py --input fixtures/images 

# Google AI Studio provider (free API key from aistudio.google.com)
python run_pipeline.py --input fixtures/texts --provider google --google-api-key YOUR_KEY

# Export results
python run_pipeline.py --input fixtures/texts \
    --export-json data/output.json \
    --export-csv  data/output.csv
```

**All CLI flags:**

| Flag | Default | Description |
|---|---|---|
| `--input` / `-i` | `fixtures/images` | Folder of prescription files |
| `--provider` | `mock` | `mock` or `google` |
| `--google-api-key KEY` | `$GOOGLE_API_KEY` | Google AI Studio key |
| `--db PATH` | `data/reviews.db` | SQLite database path |
| `--template NAME` | `extraction_v1.txt` | Prompt template filename |
| `--export-json PATH` | — | Write results to JSON |
| `--export-csv PATH` | — | Write results to CSV |

### Streamlit reviewer UI

```bash
streamlit run ui/app.py
```

Open `http://localhost:8501`. Use the sidebar to choose an input folder, select a provider (Mock or Google Gemma), run the pipeline, and filter records by status or file type.

> **Note:** Stop Streamlit (Ctrl+C) before deleting `data/reviews.db` — it holds the file open and `del` will silently fail while the process is running.

### Reset the database

```bash
# PowerShell
Remove-Item -Force data\reviews.db

# bash / macOS / Linux
rm -f data/reviews.db
```

The database is recreated automatically on the next pipeline run.

### Environment variables

```bash
# Windows PowerShell
$env:GOOGLE_API_KEY = "AIza..."

# macOS / Linux
export GOOGLE_API_KEY="AIza..."
```

Store credentials in a local `.env` file — excluded from git by `.gitignore`.

---

## Inference providers

### Mock (default)

Regex-based extraction from OCR text. No model, no credentials, no network calls.
Handles Indian prescription formats: `Name :` label, `(1)` / `1.` numbered medications,
`Age :`, `60/M` age/gender shorthand, `DD/MM/YYYY` and `DD/MM/YY` dates,
OCR misreads of `Dr.` (e.g. `De.`, `Dn.`, `dy.`).

```bash
python run_pipeline.py --provider mock
```

### Google AI Studio (`--provider google`)

Uses a configurable Gemma model via Google AI Studio as a free MedGemma substitute.
Free API key at `aistudio.google.com`. No GPU or subscription required.

```bash
python run_pipeline.py --provider google --google-api-key AIza...
```

- Auto-retries on errors — up to **5 attempts**:
  - `429 RESOURCE_EXHAUSTED` — waits the duration requested in the error message (+ 5 s buffer)
  - `500 / 503` server errors — retries after 15 s
- 4-second delay between requests when processing a folder (avoids hitting free-tier rate limits)
- To switch to real MedGemma: change `MODEL_ID` in `app/providers/google_gemma_provider.py` and set `supports_vision=True`

### Adding a custom provider

Implement the `MedGemmaProvider` ABC — the pipeline requires no other changes:

```python
from app.providers.base import MedGemmaProvider, MedGemmaResponse
from app.schema import RuntimeMode

class MyEndpointProvider(MedGemmaProvider):
    runtime = RuntimeMode.hosted

    def run(self, prompt: str, image=None) -> MedGemmaResponse:
        response_text = my_api.call(prompt)
        return MedGemmaResponse(
            raw_text=response_text,
            latency_ms=0,
            model_name="medgemma",
            model_version="4b-it",
        )
```

---

## Output schema

Every processed record is stored and exported in this shape:

```json
{
  "record_id": "uuid5-deterministic-string",
  "source_file": "fixtures/images/sample_prescription_10.png",
  "method": "medgemma",
  "extracted": {
    "hospital_name": "Apollo Hospitals",
    "hospital_address": "154/11, Bannerghatta Road, Bangalore - 560 076",
    "patient_name": "Arjun Mehta",
    "patient_age": "38",
    "prescriber_name": "Dr. P. Sharma",
    "prescription_date": "2024-06-15",
    "medications": [
      {
        "medication_name": "Amlodipine",
        "dosage": "5",
        "unit": "mg",
        "frequency": "OD",
        "route": null,
        "duration": "30 days",
        "special_instructions": null,
        "uncertainty_notes": null
      }
    ]
  },
  "review": {
    "status": "pending",
    "reviewer_notes": null,
    "reviewed_at": null
  },
  "run_metadata": {
    "model_name": "medgemma",
    "model_version": "mock-1.0",
    "runtime": "mock",
    "latency_ms": 1.43,
    "prompt_template": "extraction_v1.txt",
    "parse_success": true,
    "hardware_info": {
      "os": "Windows",
      "os_version": "...",
      "python": "3.14.3",
      "machine": "AMD64",
      "processor": "Intel64 Family..."
    }
  }
}
```

Review status values: `pending` · `approved` · `edited` · `rejected`

Runtime values: `mock` · `local` · `hosted`

---

## Export formats

### JSON (`--export-json`)

One JSON object per record, full nested schema. Suitable for downstream processing.

### CSV (`--export-csv`)

One row per medication. Record-level fields — `record_id`, `patient_name`, `patient_age`,
`prescriber_name`, `hospital_name`, `prescription_date`, `review_status`, `model_name`,
`runtime`, `latency_ms`, etc. — are repeated on every medication row.

---

## Prompt templates

Templates live in `app/prompts/` as plain `.txt` files.
The placeholder `$source_text` is replaced at runtime with the prescription content (OCR text or raw `.txt`).

| Template | Style |
|---|---|
| `extraction_v1.txt` | Detailed — role description, full field list, strict JSON rules, uncertainty guidance |
| `extraction_v1_minimal.txt` | Terse — bare instruction + expected JSON shape only |

To add a template: drop a `.txt` file into `app/prompts/` and pass `--template <filename>`.
No code changes needed.

When no text is available (image with empty OCR output), the placeholder
`[No text provided - image input only]` is injected and the provider returns a stub extraction.

---

## Run metadata

Every record captures the following for comparison across model versions or prompt variants:

| Field | Description |
|---|---|
| `model_name` | e.g. `medgemma`, `gemma` |
| `model_version` | e.g. `mock-1.0`, `models/gemma-4-31b-it` |
| `runtime` | `mock` · `local` · `hosted` |
| `latency_ms` | Wall-clock inference time in milliseconds |
| `prompt_template` | Template filename used |
| `parse_success` | `true` if JSON was extracted and schema-validated |
| `hardware_info.os` | Operating system |
| `hardware_info.python` | Python version |
| `hardware_info.machine` | CPU architecture |
| `hardware_info.processor` | Processor string |

A JSONL line is also appended to `data/run_log.jsonl` for each record, enabling offline comparison across runs.

---

## Tests

```bash
python -m pytest tests/ -q
```

83 tests across 11 modules:

| Module | Tests | What it covers |
|---|---|---|
| `test_schema.py` | 4 | PrescriptionRecord defaults, roundtrip serialisation |
| `test_prompts.py` | 4 | Template load, render, no-text fallback |
| `test_mock_provider.py` | 8 | Response shape, JSON fence, field parsing |
| `test_parser.py` | 11 | Fence/bare/commentary JSON, dict normalisation, failure cases |
| `test_ingestion.py` | 7 | Text + image load, unsupported extension, skip-on-error |
| `test_preprocessor.py` | 8 | Resize, aspect ratio, grayscale, contrast |
| `test_store.py` | 10 | CRUD, upsert, list/filter, delete, count |
| `test_export.py` | 10 | JSON validity, CSV structure, file write |
| `test_pipeline.py` | 7 | Folder run, store save, metadata, single-doc |
| `test_run_logger.py` | 9 | Hardware info, log append, read-all, pipeline integration |
| `test_real_providers.py` | 5 | Guard clauses (ValueError on missing creds), runtime attribute |

---

## Limitations & safety

### This is not a clinical tool

Outputs are draft extractions for human review only. They are **not medical advice** and
must not be treated as clinically valid without qualified human review.

### No real data

This repository must not contain real prescription data, real patient data, or any PHI.
All fixtures are synthetically generated. `.gitignore` excludes `data/`, `fixtures/real/`, and `fixtures/private/`.

### OCR accuracy

Tesseract performs well on clean printed text but degrades on:
- Handwritten or cursive text — fixtures p04–p06 demonstrate this; all fields return `null`
- Low-resolution scans (below ~150 dpi effective resolution)
- Heavy slant, rotation, or poor contrast

The multi-PSM pipeline and Otsu binarisation mitigate many printed-text cases but cannot recover cursive handwriting. A vision-capable LLM (e.g. real MedGemma) is required for those inputs.

### Mock provider limitations

`MockMedGemmaProvider` uses regex only — it has no medical understanding. It extracts well from the Pillow-generated fixtures (p10–p21) but cannot read handwritten inputs. Common OCR misreads (`5`→`S`, `Dr.`→`De.`, `rn`→`m`) are partially handled by pattern variants.

### Known failure cases

| Case | Behaviour |
|---|---|
| No JSON in model output | Parser returns empty extraction, `parse_success=false`, note in `reviewer_notes` |
| Malformed JSON | Same as above |
| OCR returns empty string | Prompt uses `[No text provided]` placeholder; stub extraction returned |
| Handwritten prescriptions | All fields `null` — Tesseract cannot read cursive |
| Stale Streamlit DB | Stop Streamlit before deleting `data/reviews.db` — it holds the file open |
| Google AI Studio 429 / 500 / 503 | Auto-retried up to 5× — 429 waits the API-specified delay; 500/503 retries after 15 s |

---

## Scaling & Azure integration

The adapter boundaries are designed so each component can be swapped for a cloud service
without changing the pipeline, parser, schema, UI, or tests:

| Adapter | File | Local impl | Cloud swap-in |
|---|---|---|---|
| `DocumentIngestionProvider` | `app/ingestion.py` | Folder scan | Azure Blob Storage trigger, Service Bus queue |
| `ImagePreprocessor` / `ocr_image` | `app/preprocessor.py` | Pillow + Tesseract (Otsu) | Azure Document Intelligence (`prebuilt-read`) |
| `MedGemmaProvider` | `app/providers/` | Mock / Google AI Studio | Azure ML endpoint, Azure AI Foundry, Vertex AI |
| `ReviewStore` | `app/store.py` | SQLite | PostgreSQL, Azure Cosmos DB, Azure SQL MI |
| `ExportWriter` | `app/export.py` | Local JSON / CSV | Azure Blob output binding, Event Hub |
| Orchestration | `app/pipeline.py` | Single process | Azure Durable Functions (fan-out over blob container) |
| Observability | `app/run_logger.py` | JSONL file | Azure Monitor, Application Insights |

Each swap touches one file. Everything else remains unchanged.

---

> Original scenario specification: [docs/SPEC.md](docs/SPEC.md)
> Detailed technical documentation: [docs/README.md](docs/README.md)
