from __future__ import annotations
import uuid
from pathlib import Path
from typing import Optional

from app.ingestion import DocumentIngestionProvider, Document
from app.preprocessor import ImagePreprocessor, ocr_image
from app.providers.base import MedGemmaProvider
from app.prompts import render_extraction_prompt
from app.parser import parse_extraction_response
from app.store import ReviewStore
from app.run_logger import RunLogger, get_hardware_info
from app.schema import PrescriptionRecord, RunMetadata, RuntimeMode


class Pipeline:
    """Orchestrates the full prescription extraction flow.

    Ingests documents, runs optional OCR, calls the MedGemma provider,
    parses the response, saves to the review store, and logs run metadata.
    """

    def __init__(
        self,
        provider: MedGemmaProvider,
        store: ReviewStore,
        preprocessor: Optional[ImagePreprocessor] = None,
        prompt_template: str = "extraction_v1.txt",
        run_logger: Optional[RunLogger] = None,
        use_ocr: bool = True,
    ):
        """
        Args:
            provider: MedGemma backend (mock, local HF, HF API, Google AI, etc.).
            store: ReviewStore instance for persisting records.
            preprocessor: ImagePreprocessor; defaults to standard config.
            prompt_template: Filename inside app/prompts/ to use.
            run_logger: RunLogger for JSONL metadata; defaults to data/run_log.jsonl.
            use_ocr: If True, run Tesseract OCR on image inputs before prompting.
        """
        self.provider = provider
        self.store = store
        self.preprocessor = preprocessor or ImagePreprocessor()
        self.prompt_template = prompt_template
        self.run_logger = run_logger or RunLogger()
        self._hardware = get_hardware_info()
        self.use_ocr = use_ocr

    def run_folder(self, folder: str | Path) -> list[PrescriptionRecord]:
        """Process all supported files in a folder and return saved records."""
        import time as _time
        from app.schema import RuntimeMode
        docs = DocumentIngestionProvider(folder).load_all()
        records = []
        for i, doc in enumerate(docs):
            record = self.run_document(doc)
            records.append(record)
            print(f"  {doc.file_name}  ->  {record.record_id[:8]}...  [{record.review.status.value}]")
            # add a small delay between requests for hosted providers to avoid rate limits
            if self.provider.runtime == RuntimeMode.hosted and i < len(docs) - 1:
                _time.sleep(4)
        return records

    def run_document(self, doc: Document) -> PrescriptionRecord:
        """Process a single document: preprocess → prompt → infer → parse → save."""
        image = None
        source_text = doc.text

        if doc.input_type == "image" and doc.image is not None:
            image = self.preprocessor.process(doc.image)
            if self.use_ocr:
                source_text = ocr_image(image) or None

        prompt = render_extraction_prompt(
            source_text=source_text,
            template_name=self.prompt_template,
        )

        response = self.provider.run(prompt, image=image)
        parse_result = parse_extraction_response(response.raw_text)

        record = PrescriptionRecord(
            record_id=str(uuid.uuid5(uuid.NAMESPACE_URL, doc.file_path)),
            source_file=doc.file_path,
            extracted=parse_result.extraction,
            run_metadata=RunMetadata(
                model_name=response.model_name,
                model_version=response.model_version,
                runtime=self.provider.runtime,
                latency_ms=round(response.latency_ms, 2),
                prompt_template=self.prompt_template,
                hardware_info=self._hardware,
                parse_success=parse_result.success,
            ),
        )

        if not parse_result.success:
            record.review.reviewer_notes = f"Parse error: {parse_result.error}"

        self.store.save(record)
        self.run_logger.log(record)
        return record
