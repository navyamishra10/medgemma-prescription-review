from app.schema import (
    PrescriptionRecord,
    PrescriptionExtraction,
    MedicationItem,
    ReviewInfo,
    RunMetadata,
    ReviewStatus,
    RuntimeMode,
)


def test_prescription_record_defaults():
    record = PrescriptionRecord(source_file="test.png")
    assert record.source_file == "test.png"
    assert record.method == "medgemma"
    assert record.review.status == ReviewStatus.pending
    assert record.run_metadata.runtime == RuntimeMode.mock
    assert isinstance(record.record_id, str)
    assert len(record.record_id) > 0


def test_medication_item_all_optional():
    med = MedicationItem()
    assert med.medication_name is None


def test_prescription_extraction_empty_medications():
    extraction = PrescriptionExtraction()
    assert extraction.medications == []


def test_full_record_roundtrip():
    record = PrescriptionRecord(
        source_file="rx.txt",
        extracted=PrescriptionExtraction(
            patient_name="John Doe",
            medications=[
                MedicationItem(medication_name="Amoxicillin", dosage="500", unit="mg")
            ],
        ),
    )
    data = record.model_dump()
    restored = PrescriptionRecord(**data)
    assert restored.extracted.patient_name == "John Doe"
    assert restored.extracted.medications[0].medication_name == "Amoxicillin"
