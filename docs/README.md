# MedGemma Prescription Review — Technical Documentation

---

## Table of Contents

1. [Setup](#1-setup)
2. [Running the project](#2-running-the-project)
3. [Architecture](#3-architecture)
4. [Components](#4-components)
5. [Extraction schema](#5-extraction-schema)
6. [Inference providers](#6-inference-providers)
7. [OCR pipeline](#7-ocr-pipeline)
8. [Prompt templates](#8-prompt-templates)
9. [Reviewer UI](#9-reviewer-ui)
10. [Run metadata](#10-run-metadata)
11. [Persistence](#11-persistence)
12. [Export](#12-export)
13. [Adapter boundaries](#13-adapter-boundaries)
14. [Limitations and safety](#14-limitations-and-safety)
15. [Scaling notes](#15-scaling-notes)
16. [Azure integration notes](#16-azure-integration-notes)
17. [Quality report](#17-quality-report)

---

## 1. Setup

### Requirements

- Python 3.11+
- Tesseract OCR 5 (required for image inputs)
- 4 GB RAM minimum (mock mode); more for hosted providers
- No GPU required

### Install

```bash
git clone <repo-url>
cd medgemma-prescription-review

python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS / Linux

pip install -r requirements.txt
```

### Dependencies (`requirements.txt`)

| Package | Purpose |
|---|---|
| `pydantic>=2.0` | Schema validation and serialisation |
| `python-dotenv>=1.0` | Load credentials from `.env` |
| `streamlit>=1.35` | Reviewer UI |
| `pillow>=10.0` | Image loading, preprocessing, and OCR prep |
| `pytesseract>=0.3.10` | Tesseract OCR binding |
| `pytest>=8.0` | Test runner |
| `google-genai` | Google AI Studio client (`genai.Client`) |
| `numpy` | Otsu's threshold computation in OCR pipeline |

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

### Environment variables

No environment variables are required for mock mode.

```bash
# Windows PowerShell
$env:GOOGLE_API_KEY = "AIza..."

# macOS / Linux
export GOOGLE_API_KEY="AIza..."
```

Store credentials in a local `.env` file — it is excluded from git by `.gitignore`.

### Generate synthetic fixtures

```bash
python scripts/generate_prescription_images.py
```

Produces 12 printed-style prescription PNGs (`sample_prescription_10.png` through `21.png`) in `fixtures/images/` using Pillow with Calibri/Arial fonts. No real data used.

---

## 2. Running the project

### CLI pipeline

```bash
# Text inputs — mock provider (no model or credentials needed)
python run_pipeline.py --input fixtures/texts

# Image inputs — requires Tesseract
python run_pipeline.py --input fixtures/images

# Google AI Studio provider
python run_pipeline.py --input fixtures/texts --provider google --google-api-key AIza...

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

Open `http://localhost:8501`. Use the sidebar to select an input folder, choose a provider (Mock or Google Gemma), run the pipeline, and filter records by status or file type.

> **Provider selector** — the sidebar radio button lets you switch between Mock (regex, offline) and Google Gemma (AI, requires `GOOGLE_API_KEY` in `.env`) without restarting the server or typing any terminal commands. A warning is shown if you choose Google Gemma but no API key is found.

> **Important:** Stop Streamlit before deleting `data/reviews.db` — Streamlit holds the file open and `del` will silently fail while the process runs.

### Run tests

```bash
python -m pytest tests/ -q      # 83 tests, all should pass
```

### Reset the database

```bash
# Stop Streamlit first (Ctrl+C), then:
Remove-Item -Force data\reviews.db         # PowerShell
rm -f data/reviews.db                      # bash / macOS / Linux
```

The database is recreated automatically on the next pipeline run.

---

## 3. Architecture

### Data flow

```
Prescription file (.txt / .png / .jpg / ...)
        │
        ▼
DocumentIngestionProvider          app/ingestion.py
  routes by file extension
  .txt  → read UTF-8 text
  image → PIL.Image.open() → convert RGB
        │
        ▼
ImagePreprocessor  (images only)   app/preprocessor.py
  resize to max 1024×1280
  autocontrast, contrast ×1.3, brightness ×1.1
  ┌─ ocr_image() ──────────────────────────────────────┐
  │  1. Grayscale + scale to 2400px long side (upscale)│
  │  2. MedianFilter (denoise)                         │
  │  3. UnsharpMask (sharpen edges)                    │
  │  4. Otsu adaptive binarisation (numpy histogram)   │
  │  5. Tesseract PSM 6, 4, 3 — keep longest result   │
  └────────────────────────────────────────────────────┘
        │ OCR text (or NO_TEXT_PLACEHOLDER if blank)
        ▼
render_extraction_prompt()         app/prompts/__init__.py
  loads .txt template
  substitutes $source_text placeholder
        │
        ▼
MedGemmaProvider  [swappable ABC]  app/providers/
  ├─ MockMedGemmaProvider    regex extraction, no model needed
  └─ GoogleGemmaProvider     Gemma model via Google AI Studio (configurable)
        │ MedGemmaResponse(raw_text, latency_ms, model_name, model_version)
        ▼
parse_extraction_response()        app/parser.py
  1. Extract JSON — ```json fence → bare fence → outermost { }
  2. Normalise medications dict → list (handles model quirks)
  3. PrescriptionExtraction.model_validate() (Pydantic v2)
  Returns ParseResult(success=False, error=...) — never raises
        │
        ▼
PrescriptionRecord  (Pydantic)     app/schema.py
  record_id   — uuid5(NAMESPACE_URL, file_path) — deterministic, no duplicates
  extracted   — PrescriptionExtraction
  review      — ReviewInfo (status=pending)
  run_metadata — RunMetadata
        │
        ├──► ReviewStore.save()    app/store.py      → data/reviews.db  (SQLite upsert)
        └──► RunLogger.log()       app/run_logger.py → data/run_log.jsonl

Human reviewer                     ui/app.py  (Streamlit, localhost:8501)
  sidebar: folder picker, Run Pipeline, filter by status, filter by file type
  main: source image/text | extracted fields | raw JSON | run metadata
  actions: Approve / Edit (with notes) / Reject
        │
        ▼
ExportWriter                       app/export.py
  → JSON  (one object per record)
  → CSV   (one row per medication, record-level fields repeated)
```

### File structure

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
│                                (p01–p09: handwriting-style, p10–p21: printed Pillow-generated)
│
├── scripts/
│   └── generate_prescription_images.py  Generates p10–p21 via Pillow
│
├── tests/                       83 pytest tests (11 modules)
│
├── docs/
│   ├── README.md                This file — detailed technical documentation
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

## 4. Components

### `DocumentIngestionProvider` — `app/ingestion.py`

Loads all supported files from a folder, routing by extension.

- Supported text: `.txt`
- Supported images: `.png`, `.jpg`, `.jpeg`, `.tiff`, `.bmp`
- Skips unreadable files with a warning — never aborts the batch
- Returns `Document` dataclass: `file_path`, `file_name`, `input_type`, `text`, `image`

### `ImagePreprocessor` — `app/preprocessor.py`

Prepares images for model input:

- Resize to max 1024×1280 (preserves aspect ratio)
- `ImageOps.autocontrast` (cutoff=1)
- `ImageEnhance.Contrast` ×1.3
- `ImageEnhance.Brightness` ×1.1

### `ocr_image()` — `app/preprocessor.py`

Tesseract OCR pipeline optimised for prescription images:

1. Grayscale conversion
2. Scale up so the long side reaches 2400 px (upscale only — never downsample)
3. `MedianFilter(size=3)` — removes salt-and-pepper noise
4. `UnsharpMask(radius=2, percent=150, threshold=3)` — sharpens thin strokes
5. Otsu's adaptive binarisation — computes globally optimal threshold from the image histogram using numpy; outperforms a fixed threshold on photos with uneven lighting
6. Run Tesseract with PSM 6, PSM 4, and PSM 3 in turn; keep whichever result yields the most text
7. Falls back gracefully if numpy is absent (uses threshold=128)

### `Pipeline` — `app/pipeline.py`

Orchestrates the full flow. Key details:

- `record_id` is `uuid5(NAMESPACE_URL, file_path)` — deterministic, so re-running on the same file updates the existing record (upsert) instead of creating a duplicate
- `use_ocr=True` (default) — runs `ocr_image()` on images before prompting
- Passes the processed `PIL.Image` to the provider alongside the OCR text for providers that support vision input

### `parse_extraction_response()` — `app/parser.py`

Extracts and validates JSON from raw model output. Tries three strategies in order:

1. ` ```json ... ``` ` fenced block
2. ` ``` ... ``` ` fenced block (if content starts with `{`)
3. Outermost `{ ... }` in the text

Normalises `medications` dict → list (handles models that return `{"0": {...}, "1": {...}}`).
Never raises — returns `ParseResult(success=False, error=...)` on any failure.

### `ReviewStore` — `app/store.py`

SQLite-backed store with per-call connections (no persistent connection held open).

- `save()` — `ON CONFLICT(record_id) DO UPDATE SET` upsert
- `get(record_id)` → `PrescriptionRecord | None`
- `update_review(record_id, status, notes)` — stamps `reviewed_at`
- `list_all()` / `list_by_status(status)` — ordered by `created_at`
- `delete(record_id)` / `count()`

### `RunLogger` — `app/run_logger.py`

Appends one JSON line per record to `data/run_log.jsonl`. Captured per line:
`logged_at`, `record_id`, `source_file`, `model_name`, `model_version`, `runtime`, `latency_ms`, `prompt_template`, `parse_success`, `hardware`, `review_status`.

### `ExportWriter` — `app/export.py`

- **JSON** — `to_json_str()` / `export_json()` — one object per record, full nested schema
- **CSV** — `to_csv_str()` / `export_csv()` — one row per medication; record-level fields (`record_id`, `patient_name`, `patient_age`, `prescriber_name`, `review_status`, `model_name`, `runtime`, `latency_ms`, etc.) repeated on every row

---

## 5. Extraction schema

### `PrescriptionExtraction`

| Field | Type | Description |
|---|---|---|
| `hospital_name` | `str \| None` | Hospital or clinic name |
| `hospital_address` | `str \| None` | Address line |
| `patient_name` | `str \| None` | Patient full name |
| `patient_age` | `str \| None` | Numeric string e.g. `"52"` — derived from stated age, `60/M` shorthand, or DOB |
| `prescriber_name` | `str \| None` | Doctor name with title |
| `prescription_date` | `str \| None` | ISO `YYYY-MM-DD` |
| `medications` | `list[MedicationItem]` | One entry per medication |

### `MedicationItem`

| Field | Type | Description |
|---|---|---|
| `medication_name` | `str \| None` | Drug name |
| `dosage` | `str \| None` | Numeric value |
| `unit` | `str \| None` | `mg`, `mcg`, `ml`, `IU`, etc. |
| `frequency` | `str \| None` | e.g. `OD`, `BD`, `TDS` |
| `route` | `str \| None` | e.g. `oral`, `inhaler` |
| `duration` | `str \| None` | e.g. `30 days` |
| `special_instructions` | `str \| None` | e.g. `Take with food` |
| `uncertainty_notes` | `str \| None` | Populated when OCR or model is uncertain |

### Full record shape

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

---

## 6. Inference providers

All providers implement the `MedGemmaProvider` ABC (`app/providers/base.py`):

```python
class MedGemmaProvider(ABC):
    runtime: RuntimeMode

    @abstractmethod
    def run(self, prompt: str, image: Optional[Image.Image] = None) -> MedGemmaResponse:
        ...
```

### `MockMedGemmaProvider` (default)

Regex-based extraction from OCR text. No model, no credentials, no network calls.
Handles Indian prescription formats: `Name :` label, `(1)` / `1.` medication numbering,
`Age :`, `60/M` age/gender shorthand, `DD/MM/YYYY` and `DD/MM/YY` dates,
OCR misreads of `Dr.` (`De.`, `Dn.`, `Di.`, `dy.`).

Use for development, CI, and fixture smoke-testing.

### `GoogleGemmaProvider`

Uses a configurable Gemma model via Google AI Studio as a free MedGemma substitute. The active model is set by `MODEL_ID` in `app/providers/google_gemma_provider.py`.

- Free API key from `aistudio.google.com`
- Text-only by default; set `supports_vision=True` to send the image alongside OCR text
- Auto-retries on errors — **up to 5 attempts**:
  - `429 RESOURCE_EXHAUSTED` — reads the retry delay from the API error message and waits that long + 5 s
  - `500 / 503` server errors — retries after 15 s
- 4-second delay between prescriptions when running `run_folder()` to stay within free-tier rate limits
- To switch to real MedGemma: change `MODEL_ID` in `google_gemma_provider.py` and set `supports_vision=True`

```bash
python run_pipeline.py --provider google --google-api-key AIza...
```

### Adding a custom provider

```python
from app.providers.base import MedGemmaProvider, MedGemmaResponse
from app.schema import RuntimeMode

class MyAzureEndpointProvider(MedGemmaProvider):
    runtime = RuntimeMode.hosted

    def run(self, prompt: str, image=None) -> MedGemmaResponse:
        response_text = my_azure_api.call(prompt)
        return MedGemmaResponse(
            raw_text=response_text,
            latency_ms=0,
            model_name="medgemma",
            model_version="4b-it",
        )
```

Pass it to `Pipeline` — no other changes needed.

---

## 7. OCR pipeline

The OCR pipeline in `ocr_image()` (`app/preprocessor.py`) was designed around real Indian prescription images with uneven phone-camera lighting and mixed print/handwriting.

**Key design decisions:**

| Step | Reason |
|---|---|
| Scale to 2400px long side | Tesseract accuracy degrades below ~150 dpi effective resolution |
| MedianFilter before sharpening | Prevents noise spikes from being amplified by UnsharpMask |
| Otsu's threshold (numpy) | Computes the globally optimal binarisation threshold per image; fixed threshold (e.g. 140) fails on dark or high-contrast photos |
| Try PSM 6, 4, 3 | PSM 6 (uniform block) is best for clean prints; PSM 4 handles variable columns; PSM 3 (auto) catches others — longest result wins |
| OEM 1 first, OEM 3 fallback | OEM 1 (LSTM only) is more accurate; OEM 3 (combined) used if LSTM is unavailable |

**Known OCR limitations:**

- Cursive/handwritten prescriptions (p04–p06 in fixtures) — Tesseract cannot read them reliably; a vision-capable LLM is required
- Character confusions: `5` → `S`, `I` → `1`, `O` → `0`, `rn` → `m` — partially mitigated by the mock provider's regex patterns
- Low-contrast or rotated scans degrade accuracy regardless of pipeline tuning

---

## 8. Prompt templates

Templates live in `app/prompts/` as plain `.txt` files. The placeholder `$source_text` is substituted at runtime with the prescription content (OCR text or raw `.txt`).

| Template | Style |
|---|---|
| `extraction_v1.txt` | Detailed — role description, full field list, strict JSON formatting rules, uncertainty guidance |
| `extraction_v1_minimal.txt` | Terse — bare instruction + expected JSON shape only |

To add a template: drop a `.txt` file into `app/prompts/` and pass `--template <filename>`. No code changes needed.

When no text is available (image with empty OCR output), the placeholder `[No text provided - image input only]` is injected and the provider returns a stub extraction with `uncertainty_notes` set.

---

## 9. Reviewer UI

Streamlit app at `ui/app.py`, served at `http://localhost:8501`.

### Sidebar

- **Input folder picker** — `fixtures/images` (default) or `fixtures/texts`
- **Provider selector** — radio button to choose between:
  - *Mock (regex — offline)* — no API key needed, extracts via regex
  - *Google Gemma (AI — needs API key)* — calls Google AI Studio; shows a warning if `GOOGLE_API_KEY` is not in `.env`
- **▶ Run Pipeline** — processes the selected folder with the chosen provider, saves to DB, reruns the page
- **Filter by status** — All / pending / approved / edited / rejected
- **Filter by file type** — All / Images / Texts
- **Record list** — status icon + filename button for each record

### Main area

Two-column layout per record:

**Left column — Source Prescription**
- `.txt` files: rendered as a code block
- Image files: displayed inline with `st.image()`

**Right column — Extracted Data (three tabs)**

| Tab | Content |
|---|---|
| Extracted Fields | Hospital name/address, Patient name, Age (hidden when None), Prescriber, Date, Medications (expandable per medication) |
| Raw JSON | `st.json(record.extracted.model_dump())` |
| Run Metadata | Model name/version, runtime, latency, prompt template |

**Review panel** (below columns)
- Current status badge
- Reviewer notes text area
- Approve / Mark Edited / Reject buttons — update DB and rerun

**Export panel** (bottom)
- Download JSON / Download CSV buttons (all records in current DB)
- Record count

---

## 10. Run metadata

Every record captures the following for later comparison across model versions or prompt variants:

| Field | Description |
|---|---|
| `model_name` | e.g. `medgemma` or `gemma` |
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

## 11. Persistence

### SQLite database (`data/reviews.db`)

Single `records` table:

```sql
CREATE TABLE records (
    record_id  TEXT PRIMARY KEY,
    source_file TEXT NOT NULL,
    status     TEXT NOT NULL DEFAULT 'pending',
    data       TEXT NOT NULL,       -- full PrescriptionRecord as JSON
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
)
```

- `record_id` is `uuid5(NAMESPACE_URL, file_path)` — deterministic per source file
- Re-running the pipeline upserts (`ON CONFLICT DO UPDATE`) — no duplicate records
- Per-call connections (`sqlite3.connect()`) — no persistent handle held open

### JSONL run log (`data/run_log.jsonl`)

One line per processed document. Survives DB wipes — useful for comparing latency across runs or providers.

---

## 12. Export

### JSON

One object per record, full nested schema including all `extracted`, `review`, and `run_metadata` fields. Downloaded via **⬇ Download JSON** button or written by `--export-json`.

### CSV

One row per medication. Record-level fields are repeated on every medication row.

Columns: `record_id`, `source_file`, `method`, `hospital_name`, `hospital_address`, `patient_name`, `patient_age`, `prescriber_name`, `prescription_date`, `medication_name`, `dosage`, `unit`, `frequency`, `route`, `duration`, `special_instructions`, `uncertainty_notes`, `review_status`, `reviewer_notes`, `reviewed_at`, `model_name`, `model_version`, `runtime`, `latency_ms`, `prompt_template`.

---

## 13. Adapter boundaries

Each component sits behind an interface. Swapping a component touches one file — the pipeline, parser, schema, UI, and tests remain unchanged.

| Adapter | File | Current implementation | Cloud swap-in |
|---|---|---|---|
| `DocumentIngestionProvider` | `app/ingestion.py` | Local folder scan | Azure Blob Storage trigger, Service Bus queue |
| `ImagePreprocessor` / `ocr_image` | `app/preprocessor.py` | Pillow + Tesseract (Otsu) | Azure Document Intelligence (`prebuilt-read`) |
| `MedGemmaProvider` | `app/providers/` | `MockMedGemmaProvider` / `GoogleGemmaProvider` | Azure ML endpoint, Azure AI Foundry, Vertex AI |
| `ReviewStore` | `app/store.py` | SQLite | PostgreSQL, Azure Cosmos DB, Azure SQL MI |
| `ExportWriter` | `app/export.py` | Local JSON / CSV | Azure Blob output binding, Event Hub |
| Orchestration | `app/pipeline.py` | Single process, synchronous | Azure Durable Functions (fan-out over blob container) |
| Observability | `app/run_logger.py` | JSONL file | Azure Monitor, Application Insights |

---

## 14. Limitations and safety

### This is not a clinical tool

Outputs are draft extractions for human review only. They are **not medical advice** and must not be treated as clinically valid without qualified human review.

### No real data

This repository must not contain real prescription data, real patient data, or any PHI. All fixtures are synthetically generated. `.gitignore` excludes `data/`, `fixtures/real/`, and `fixtures/private/`.

### OCR accuracy

Tesseract performs well on clean printed text but degrades on:
- Handwritten or cursive text — fixtures p04–p06 demonstrate this; all fields return `null` for these inputs
- Low-resolution scans (below ~150 dpi effective)
- Heavy slant, rotation, or poor contrast

OCR errors are expected. The mock provider's regex patterns handle common misreads (`5`→`S`, `rn`→`m`, `De.`/`Dn.` instead of `Dr.`, etc.). The `uncertainty_notes` field surfaces unresolvable ambiguity for human attention.

### Mock provider limitations

`MockMedGemmaProvider` uses regex only — it cannot understand medical context. It works well on the generated fixtures (p10–p21, printed text) but cannot read handwritten inputs (p04–p06). The real MedGemma model is a vision-language model that reads images natively and does not require a separate OCR step.

### Known failure cases

| Case | Behaviour |
|---|---|
| No JSON in model output | Parser returns empty extraction, `parse_success=false`, note in `reviewer_notes` |
| Malformed JSON | Same as above |
| OCR returns empty string | Prompt uses `[No text provided]` placeholder; image-only extraction path |
| Stale DB records in Streamlit | Stop Streamlit before deleting the DB file (it holds a file lock) |
| Google AI Studio 503 | Auto-retried up to 3× with 15 s delay |
| Handwritten prescriptions | All fields `null` — Tesseract cannot read cursive; requires a vision LLM |

---

## 15. Scaling notes

The current implementation is designed for local, single-user use with small batches of fixtures.

| Concern | Current | Production path |
|---|---|---|
| Input volume | Local folder scan | Azure Blob Storage trigger, Service Bus queue |
| Model serving | Mock / Google AI Studio | Azure ML endpoint, Vertex AI, dedicated GPU server |
| Persistence | SQLite (single file, per-call connections) | PostgreSQL, Azure Cosmos DB, or Azure SQL MI |
| Concurrency | Single process, synchronous | Worker pool, Celery, Azure Durable Functions |
| Export | Local file write | Azure Blob output binding, Event Hub |
| UI | Single-user Streamlit | Multi-user auth, role-based review queues |
| Observability | JSONL log file | Azure Monitor, Application Insights |
| OCR | Tesseract (local) | Azure Document Intelligence (higher accuracy, handwriting support) |

---

## 16. Azure integration notes

The adapter boundaries map directly to Azure services.

### Document ingestion

Replace `DocumentIngestionProvider` with an Azure Blob Storage trigger. Prescriptions uploaded to a container fire an event that enqueues a processing job via Service Bus or Azure Queue Storage.

### Image preprocessing / OCR

Replace `ocr_image()` in `app/preprocessor.py` with a call to **Azure Document Intelligence** (`prebuilt-read`). This handles handwritten prescriptions that Tesseract cannot read.

```python
from azure.ai.documentintelligence import DocumentIntelligenceClient

client = DocumentIntelligenceClient(endpoint, credential)
result = client.begin_analyze_document("prebuilt-read", document).result()
text = "\n".join([line.content for page in result.pages for line in page.lines])
```

### Model serving

Replace `MockMedGemmaProvider` with an HTTP provider that calls a MedGemma endpoint on **Azure Machine Learning** or **Azure AI Foundry**. The `MedGemmaProvider.run()` signature stays the same — only the implementation changes.

### Persistence

Replace `ReviewStore` with a client for **Azure Cosmos DB** or **Azure SQL Database**. The `save()`, `get()`, `update_review()`, and `list_*()` methods are the only interface the pipeline calls.

### Orchestration

Wrap `Pipeline.run_document()` in an **Azure Durable Functions** activity function. The orchestrator fans out over a blob container and collects results.

### Export

Wire `ExportWriter` output to **Azure Blob Storage** output bindings or push structured records to an **Event Hub** for downstream consumers.

---

## 17. Quality report

### Text extraction (mock provider)

Running `python run_pipeline.py --input fixtures/texts` on the three `.txt` fixtures produced clean extractions — all fields populated, `parse_success=true`, no uncertainty notes. Structured text gives the regex-based mock complete, unambiguous information.

### Image extraction (mock provider via OCR pipeline)

Running the pipeline on `fixtures/images` with the mock provider:

| Image range | Source | Hospital | Prescriber | Age | Medications |
|---|---|---|---|---|---|
| p01–p03 | Synthetic printed PNG | ✅ | ✅ | — | ✅ |
| p04–p06 | Real handwritten scans | — | — | — | — (Tesseract limitation) |
| p07–p09 | Indian printed prescriptions | ✅ | Partial | Partial | ✅ |
| p10–p21 | Pillow-generated (Calibri font) | ✅ | ✅ | ✅ | ✅ |

### Extraction quality by input type

| Input type | Provider | Fields extracted | Uncertainty notes | Parse success |
|---|---|---|---|---|
| Clean text (`.txt`) | Mock (regex) | ~95% | Rarely | 100% |
| Pillow-generated image (p10–p21) | Mock (via Tesseract OCR) | ~90% | Rarely | 100% |
| Real printed image (p07–p09) | Mock (via Tesseract OCR) | ~60–70% | Sometimes | 100% |
| Handwritten image (p04–p06) | Mock (via Tesseract OCR) | ~0% | Yes | 100% (empty extraction) |
| Any image | Vision LLM (future) | ~85–95% | Fewer | ~100% |

### Known extraction issues

| Image | Issue | Cause |
|---|---|---|
| p04–p06 | All fields `null` | Cursive handwriting — Tesseract cannot read it |
| p13 | Age `null` | OCR reads `55` as `SS` — no digits to match |
| p07 | Prescriber partial | OCR reads `Dr.` as `dr.` — handled by `(?i)` flag |
| p08 | Prescriber partial | OCR reads `De.` — handled by `d[yrneo]` pattern |

### Model / runtime constraints

| Provider | Status | Constraint |
|---|---|---|
| `MockMedGemmaProvider` | **Working** | Regex only; no real inference |
| `GoogleGemmaProvider` | **Working** | Gemma 4 31B-IT via Google AI Studio (free API key); text-only mode by default |
| Real MedGemma (HuggingFace) | **Not yet connected** | `google/medgemma-4b-it` requires HF PRO or local GPU; Python ≤3.12 recommended (segfault risk on 3.14 + CPU PyTorch) |
