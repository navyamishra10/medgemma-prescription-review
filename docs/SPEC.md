# MedGemma Prescription Review Scenario

## Overview

Build a local-first prototype for evaluating MedGemma on prescription image or prescription text understanding, with structured extraction, run metadata, and a lightweight reviewer UI.

This scenario should be self-contained and limited in scope. It should use fake sample fixtures only for demo or smoke testing. Real prescription data must not be included in the public repository.

The implementation should be structured so that MedGemma serving paths can later be replaced or extended with Azure-hosted endpoints, Azure Document Intelligence preprocessing, or other managed extraction components.

## What Problem It Solves

Medical-domain models such as MedGemma may help with prescription understanding because they are designed for medical text and image comprehension. This scenario explores whether MedGemma can extract useful structured prescription information from scanned, handwritten, or OCR-derived prescription inputs in a controlled, review-first workflow.

The goal is to build a limited-scope evaluation prototype, not a production clinical system.

## Scope

The implementation should include:

- local upload or folder-based ingestion of prescription images and/or OCR text
- optional preprocessing for image inputs
- MedGemma inference path using one of:
  - local Hugging Face model execution
  - hosted model endpoint
  - Vertex AI / Model Garden path
  - another documented MedGemma-compatible serving path
- prompt or instruction templates for prescription extraction
- structured prescription output, such as:
  - patient name, if present
  - prescriber name, if present
  - prescription date
  - medication name
  - dosage
  - unit
  - frequency
  - route
  - duration
  - special instructions
  - uncertainty notes
- lightweight reviewer UI showing:
  - original prescription image or source text
  - MedGemma output
  - extracted structured fields
  - uncertainty notes where available
  - approve, edit, reject actions
- local storage of reviewed results
- export of reviewed records as JSON or CSV
- run metadata capture:
  - model name
  - model version
  - inference mode
  - latency
  - hardware or endpoint type
  - prompt template used

## Non-Goals

This work packet is not intended to cover:

- production deployment of MedGemma
- clinical validation claims
- real prescription data in the public repository
- diagnosis or treatment recommendation
- dosage correction
- PHI compliance certification
- EHR integration
- internal Florence, KidCare, Nexus, AWS, or Azure architecture
- comparison against private internal benchmarks in the public repo

## Expected Deliverables

A complete contribution should include:

- working local application or CLI plus UI
- MedGemma inference integration
- prescription extraction schema
- prompt templates or instruction templates
- reviewer UI
- local persistence for review status and corrected fields
- export function for reviewed results
- run metadata logging
- sample fake prescription fixtures for testing only
- setup documentation for local or hosted MedGemma execution
- limitations and safety notes
- notes describing where Azure-hosted model endpoints or Document Intelligence preprocessing could be plugged in later

## Success Criteria

A submission will be considered successful if:

- a reviewer can run the prototype locally or through a documented MedGemma endpoint
- MedGemma output is converted into structured prescription fields
- extracted fields can be reviewed, edited, approved, or rejected
- reviewed output can be exported
- run metadata is captured for later comparison
- no real prescription or patient data is included in the repo
- the implementation clearly states that outputs require human review and are not medical advice
- the model serving path is isolated enough that future Azure-hosted endpoints could be plugged in

## Suggested Stack

Preferred stack:

- Python
- Hugging Face Transformers or a documented hosted MedGemma endpoint
- Pillow / OpenCV for image handling if image input is supported
- Streamlit, Gradio, FastAPI plus simple frontend, or lightweight React UI
- SQLite or JSONL for local persistence
- Pydantic or JSON Schema for structured output validation

## Design Notes

The implementation should treat MedGemma as an evaluation candidate, not as a guaranteed solution.

Suggested adapter boundaries:

- `DocumentIngestionProvider`
- `ImagePreprocessor`
- `MedGemmaProvider`
- `ExtractionOutputParser`
- `ReviewStore`
- `ExportWriter`

The intended flow is:

```text
Prescription image or text
-> local ingestion
-> optional preprocessing/OCR
-> MedGemma inference
-> structured prescription draft
-> human review
-> approved/corrected export
```

If OCR is used before MedGemma, it should be documented clearly as a preprocessing step. The important distinction from the OCR + open-source LLM scenario is that MedGemma is the primary analysis model being evaluated.

## Shared Output Contract

The application should export reviewed results in a shape similar to the following so outcomes can later be compared with other prescription extraction approaches.

```json
{
  "record_id": "string",
  "source_file": "string",
  "method": "medgemma",
  "extracted": {
    "patient_name": "string",
    "prescriber_name": "string",
    "prescription_date": "YYYY-MM-DD",
    "medications": [
      {
        "medication_name": "string",
        "dosage": "string",
        "unit": "string",
        "frequency": "string",
        "route": "string",
        "duration": "string",
        "special_instructions": "string",
        "uncertainty_notes": "string"
      }
    ]
  },
  "review": {
    "status": "pending | approved | edited | rejected",
    "reviewer_notes": "string",
    "reviewed_at": "datetime"
  },
  "run_metadata": {
    "model_name": "string",
    "model_version": "string",
    "runtime": "local | hosted",
    "latency_ms": 0,
    "prompt_template": "string"
  }
}
```

## Safety and Privacy Notes

This scenario must not include real prescription data, real patient data, or real PHI in the public repository.

Outputs are draft extractions for review only. They are not medical advice and must not be treated as clinically valid without qualified human review.

## Submission Guidelines

- Fork the repository and create a feature branch for your contribution.
- Submit your work through a pull request against the main repository. Do not submit code, prescription files, screenshots containing real prescriptions, model outputs from real prescriptions, or datasets through email, chat, or shared drives.
- Open an issue first if your proposed approach changes the scope materially, introduces a major dependency, requires a hosted service by default, or needs a different runtime than the one described in this README.
- Include a short solution approach in the pull request that explains the MedGemma serving path, prompting strategy, extraction workflow, review workflow, design tradeoffs, and known limitations.
- Include architecture documentation that shows the main components, data flow, adapter boundaries, configuration files, local storage, model/runtime path, and output artifacts. A simple diagram is preferred where useful.
- Include setup and running instructions that allow a reviewer to run the project from a clean checkout using fake fixtures.
- Include deployment notes, even if the project only runs locally. State the expected runtime, environment variables, model access steps, hardware assumptions, storage paths, and optional hosted endpoints.
- Include scaling notes that explain what would need to change for larger document batches, queue-based processing, model serving, GPU scheduling, cloud storage, or managed orchestration.
- Include integration notes describing how Azure-hosted model endpoints, Azure Document Intelligence preprocessing, Durable Functions, or similar services could later be plugged in through the adapter boundaries.
- Include code documentation for public functions, configuration options, CLI commands, prompt templates, model providers, data formats, review states, and export formats.
- Include sample inputs and outputs using fake demo fixtures only. Do not include real prescriptions, real patient data, real provider data, PHI, or outputs derived from private prescriptions.
- Include tests or validation checks for core behavior, such as schema validation, MedGemma response parsing, review state updates, run metadata logging, export creation, and error handling.
- Include a short quality report or evidence section showing sample runs, known failure cases, model/runtime constraints, and how reviewers should inspect outputs.
- Keep secrets, credentials, API keys, generated caches, local model files, private documents, and local environment files out of the repository.
- Add or update `.gitignore` where needed to prevent accidental submission of local data, model artifacts, generated files, or credentials.
- Use clear commit messages and keep unrelated refactors out of the pull request.
- The pull request should be reviewable as a standalone contribution: reviewers should not need access to internal roadmaps, private prescription datasets, AWS PoCs, Azure architecture, or proprietary platform details to understand or run it.
