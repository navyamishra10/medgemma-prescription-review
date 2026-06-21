from pathlib import Path
from app.run_logger import RunLogger, get_hardware_info
from app.pipeline import Pipeline
from app.providers import MockMedGemmaProvider
from app.store import ReviewStore
from app.schema import PrescriptionRecord, RunMetadata, RuntimeMode


def make_record() -> PrescriptionRecord:
    return PrescriptionRecord(
        source_file="fixtures/texts/sample_prescription_01.txt",
        run_metadata=RunMetadata(
            model_name="medgemma",
            model_version="mock-1.0",
            runtime=RuntimeMode.mock,
            latency_ms=1.5,
            prompt_template="extraction_v1.txt",
            hardware_info={"os": "Windows", "python": "3.14"},
            parse_success=True,
        ),
    )


def test_hardware_info_has_required_keys():
    info = get_hardware_info()
    for key in ("os", "python", "machine", "processor"):
        assert key in info


def test_hardware_info_os_is_string():
    info = get_hardware_info()
    assert isinstance(info["os"], str) and len(info["os"]) > 0


def test_log_writes_entry(tmp_path):
    logger = RunLogger(log_path=tmp_path / "run_log.jsonl")
    record = make_record()
    logger.log(record)
    assert logger.count() == 1


def test_log_entry_has_required_fields(tmp_path):
    logger = RunLogger(log_path=tmp_path / "run_log.jsonl")
    logger.log(make_record())
    entry = logger.read_all()[0]
    for field in ("logged_at", "record_id", "source_file", "model_name",
                  "runtime", "latency_ms", "parse_success", "hardware"):
        assert field in entry


def test_multiple_logs_append(tmp_path):
    logger = RunLogger(log_path=tmp_path / "run_log.jsonl")
    logger.log(make_record())
    logger.log(make_record())
    logger.log(make_record())
    assert logger.count() == 3


def test_read_all_empty_when_no_file(tmp_path):
    logger = RunLogger(log_path=tmp_path / "nonexistent.jsonl")
    assert logger.read_all() == []


def test_pipeline_writes_run_log(tmp_path):
    logger = RunLogger(log_path=tmp_path / "run_log.jsonl")
    store = ReviewStore(db_path=tmp_path / "test.db")
    pipeline = Pipeline(
        provider=MockMedGemmaProvider(),
        store=store,
        run_logger=logger,
    )
    pipeline.run_folder("fixtures/texts")
    assert logger.count() == 3


def test_pipeline_logs_hardware_info(tmp_path):
    logger = RunLogger(log_path=tmp_path / "run_log.jsonl")
    store = ReviewStore(db_path=tmp_path / "test.db")
    Pipeline(provider=MockMedGemmaProvider(), store=store, run_logger=logger
             ).run_folder("fixtures/texts")
    entry = logger.read_all()[0]
    assert entry["hardware"]["os"] is not None
    assert entry["hardware"]["python"] is not None


def test_pipeline_logs_parse_success(tmp_path):
    logger = RunLogger(log_path=tmp_path / "run_log.jsonl")
    store = ReviewStore(db_path=tmp_path / "test.db")
    Pipeline(provider=MockMedGemmaProvider(), store=store, run_logger=logger
             ).run_folder("fixtures/texts")
    entries = logger.read_all()
    assert all(e["parse_success"] is True for e in entries)
