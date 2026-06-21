import csv
import json
from io import StringIO
from pathlib import Path
from app.export import ExportWriter
from app.schema import (
    PrescriptionRecord, PrescriptionExtraction,
    MedicationItem, ReviewInfo, RunMetadata, ReviewStatus, RuntimeMode,
)


def make_record(source: str = "rx.txt") -> PrescriptionRecord:
    return PrescriptionRecord(
        source_file=source,
        extracted=PrescriptionExtraction(
            hospital_name="City General Hospital",
            hospital_address="12 Elm Street",
            patient_name="Jane Doe",
            prescriber_name="Dr. Alan Smith",
            prescription_date="2024-03-15",
            medications=[
                MedicationItem(
                    medication_name="Amoxicillin",
                    dosage="500",
                    unit="mg",
                    frequency="Three times daily",
                    route="Oral",
                    duration="7 days",
                ),
                MedicationItem(
                    medication_name="Ibuprofen",
                    dosage="400",
                    unit="mg",
                    frequency="Every 6 hours",
                ),
            ],
        ),
        review=ReviewInfo(status=ReviewStatus.approved, reviewer_notes="Verified"),
        run_metadata=RunMetadata(
            model_name="medgemma",
            model_version="mock-1.0",
            runtime=RuntimeMode.mock,
            latency_ms=12.5,
            prompt_template="extraction_v1.txt",
        ),
    )


# ------------------------------------------------------------------
# JSON export
# ------------------------------------------------------------------

def test_json_str_is_valid_json():
    writer = ExportWriter()
    output = writer.to_json_str([make_record()])
    parsed = json.loads(output)
    assert isinstance(parsed, list)
    assert len(parsed) == 1


def test_json_contains_required_fields():
    writer = ExportWriter()
    parsed = json.loads(writer.to_json_str([make_record()]))[0]
    assert "record_id" in parsed
    assert "extracted" in parsed
    assert "review" in parsed
    assert "run_metadata" in parsed


def test_json_hospital_fields():
    writer = ExportWriter()
    parsed = json.loads(writer.to_json_str([make_record()]))[0]
    assert parsed["extracted"]["hospital_name"] == "City General Hospital"
    assert parsed["extracted"]["hospital_address"] == "12 Elm Street"


def test_json_medications_list():
    writer = ExportWriter()
    parsed = json.loads(writer.to_json_str([make_record()]))[0]
    meds = parsed["extracted"]["medications"]
    assert len(meds) == 2
    assert meds[0]["medication_name"] == "Amoxicillin"


def test_json_file_written(tmp_path):
    path = ExportWriter().export_json([make_record()], tmp_path / "out.json")
    assert path.exists()
    assert json.loads(path.read_text())


# ------------------------------------------------------------------
# CSV export
# ------------------------------------------------------------------

def test_csv_str_has_header():
    output = ExportWriter().to_csv_str([make_record()])
    first_line = output.splitlines()[0]
    assert "record_id" in first_line
    assert "medication_name" in first_line


def test_csv_one_row_per_medication():
    output = ExportWriter().to_csv_str([make_record()])
    reader = csv.DictReader(StringIO(output))
    rows = list(reader)
    assert len(rows) == 2
    names = {r["medication_name"] for r in rows}
    assert "Amoxicillin" in names
    assert "Ibuprofen" in names


def test_csv_record_fields_repeated_per_medication():
    output = ExportWriter().to_csv_str([make_record()])
    reader = csv.DictReader(StringIO(output))
    rows = list(reader)
    assert all(r["patient_name"] == "Jane Doe" for r in rows)
    assert all(r["review_status"] == "approved" for r in rows)


def test_csv_no_medications_writes_one_row():
    record = PrescriptionRecord(source_file="empty.txt")
    output = ExportWriter().to_csv_str([record])
    reader = csv.DictReader(StringIO(output))
    rows = list(reader)
    assert len(rows) == 1


def test_csv_file_written(tmp_path):
    path = ExportWriter().export_csv([make_record()], tmp_path / "out.csv")
    assert path.exists()
    assert path.read_text()
