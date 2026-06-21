from pathlib import Path
from app.pipeline import Pipeline
from app.providers import MockMedGemmaProvider
from app.store import ReviewStore
from app.schema import ReviewStatus


def make_pipeline(tmp_path: Path) -> Pipeline:
    return Pipeline(
        provider=MockMedGemmaProvider(),
        store=ReviewStore(db_path=tmp_path / "test.db"),
    )


def test_run_text_folder(tmp_path):
    records = make_pipeline(tmp_path).run_folder("fixtures/texts")
    assert len(records) == 3


def test_run_image_folder(tmp_path):
    records = make_pipeline(tmp_path).run_folder("fixtures/images")
    assert len(records) == 21


def test_records_saved_to_store(tmp_path):
    store = ReviewStore(db_path=tmp_path / "test.db")
    Pipeline(provider=MockMedGemmaProvider(), store=store).run_folder("fixtures/texts")
    assert store.count() == 3


def test_records_default_to_pending(tmp_path):
    records = make_pipeline(tmp_path).run_folder("fixtures/texts")
    assert all(r.review.status == ReviewStatus.pending for r in records)


def test_records_have_run_metadata(tmp_path):
    records = make_pipeline(tmp_path).run_folder("fixtures/texts")
    for r in records:
        assert r.run_metadata.model_name == "medgemma"
        assert r.run_metadata.latency_ms >= 0
        assert r.run_metadata.prompt_template == "extraction_v1.txt"


def test_run_single_document(tmp_path):
    from app.ingestion import DocumentIngestionProvider
    store = ReviewStore(db_path=tmp_path / "test.db")
    pipeline = Pipeline(provider=MockMedGemmaProvider(), store=store)
    doc = DocumentIngestionProvider("fixtures/texts").load_file(
        "fixtures/texts/sample_prescription_01.txt"
    )
    record = pipeline.run_document(doc)
    assert record.record_id is not None
    assert store.get(record.record_id) is not None


def test_source_file_recorded(tmp_path):
    records = make_pipeline(tmp_path).run_folder("fixtures/texts")
    source_files = [r.source_file for r in records]
    assert any("sample_prescription_01" in f for f in source_files)
