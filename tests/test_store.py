import pytest
from pathlib import Path
from app.store import ReviewStore
from app.schema import PrescriptionRecord, PrescriptionExtraction, MedicationItem, ReviewStatus


def make_store(tmp_path: Path) -> ReviewStore:
    return ReviewStore(db_path=tmp_path / "test.db")


def make_record(source_file: str = "rx.txt") -> PrescriptionRecord:
    return PrescriptionRecord(
        source_file=source_file,
        extracted=PrescriptionExtraction(
            patient_name="Jane Doe",
            hospital_name="City General Hospital",
            medications=[MedicationItem(medication_name="Amoxicillin", dosage="500", unit="mg")],
        ),
    )


def test_save_and_get(tmp_path):
    store = make_store(tmp_path)
    record = make_record()
    store.save(record)
    loaded = store.get(record.record_id)
    assert loaded is not None
    assert loaded.record_id == record.record_id
    assert loaded.extracted.patient_name == "Jane Doe"


def test_get_nonexistent_returns_none(tmp_path):
    store = make_store(tmp_path)
    assert store.get("does-not-exist") is None


def test_save_overwrites_existing(tmp_path):
    store = make_store(tmp_path)
    record = make_record()
    store.save(record)
    record.extracted.patient_name = "Updated Name"
    store.save(record)
    loaded = store.get(record.record_id)
    assert loaded.extracted.patient_name == "Updated Name"
    assert store.count() == 1


def test_update_review_status(tmp_path):
    store = make_store(tmp_path)
    record = make_record()
    store.save(record)
    result = store.update_review(record.record_id, ReviewStatus.approved, notes="Looks good")
    assert result is True
    loaded = store.get(record.record_id)
    assert loaded.review.status == ReviewStatus.approved
    assert loaded.review.reviewer_notes == "Looks good"
    assert loaded.review.reviewed_at is not None


def test_update_review_nonexistent_returns_false(tmp_path):
    store = make_store(tmp_path)
    result = store.update_review("no-such-id", ReviewStatus.approved)
    assert result is False


def test_list_all(tmp_path):
    store = make_store(tmp_path)
    store.save(make_record("rx1.txt"))
    store.save(make_record("rx2.txt"))
    store.save(make_record("rx3.txt"))
    records = store.list_all()
    assert len(records) == 3


def test_list_by_status(tmp_path):
    store = make_store(tmp_path)
    r1 = make_record("rx1.txt")
    r2 = make_record("rx2.txt")
    store.save(r1)
    store.save(r2)
    store.update_review(r1.record_id, ReviewStatus.approved)
    pending = store.list_by_status(ReviewStatus.pending)
    approved = store.list_by_status(ReviewStatus.approved)
    assert len(pending) == 1
    assert len(approved) == 1


def test_delete(tmp_path):
    store = make_store(tmp_path)
    record = make_record()
    store.save(record)
    assert store.delete(record.record_id) is True
    assert store.get(record.record_id) is None


def test_delete_nonexistent_returns_false(tmp_path):
    store = make_store(tmp_path)
    assert store.delete("no-such-id") is False


def test_count(tmp_path):
    store = make_store(tmp_path)
    assert store.count() == 0
    store.save(make_record("rx1.txt"))
    store.save(make_record("rx2.txt"))
    assert store.count() == 2
