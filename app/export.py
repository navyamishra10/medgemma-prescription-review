from __future__ import annotations
import csv
import json
from io import StringIO
from pathlib import Path

from app.schema import PrescriptionRecord


class ExportWriter:
    """Exports reviewed prescription records to JSON or CSV.

    JSON: one object per record matching the shared output contract.
    CSV: one row per medication (record-level fields repeated on each row).
    """

    def export_json(self, records: list[PrescriptionRecord], output_path: str | Path) -> Path:
        """Write records to a JSON file. Returns the path written."""
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.to_json_str(records), encoding="utf-8")
        return path

    def export_csv(self, records: list[PrescriptionRecord], output_path: str | Path) -> Path:
        """Write records to a CSV file (one row per medication). Returns the path written."""
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.to_csv_str(records), encoding="utf-8", newline="")
        return path

    def to_json_str(self, records: list[PrescriptionRecord]) -> str:
        """Serialise records to a JSON string without writing to disk."""
        return json.dumps([self._to_dict(r) for r in records], indent=2, default=str)

    def to_csv_str(self, records: list[PrescriptionRecord]) -> str:
        """Serialise records to a CSV string (one row per medication) without writing to disk."""
        buf = StringIO()
        writer = csv.DictWriter(buf, fieldnames=_CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        for record in records:
            base = _base_row(record)
            meds = record.extracted.medications
            if not meds:
                writer.writerow(base)
            else:
                for med in meds:
                    row = {**base}
                    row["medication_name"] = med.medication_name
                    row["dosage"] = med.dosage
                    row["unit"] = med.unit
                    row["frequency"] = med.frequency
                    row["route"] = med.route
                    row["duration"] = med.duration
                    row["special_instructions"] = med.special_instructions
                    row["uncertainty_notes"] = med.uncertainty_notes
                    writer.writerow(row)
        return buf.getvalue()

    def _to_dict(self, r: PrescriptionRecord) -> dict:
        return {
            "record_id": r.record_id,
            "source_file": r.source_file,
            "method": r.method,
            "extracted": {
                "hospital_name": r.extracted.hospital_name,
                "hospital_address": r.extracted.hospital_address,
                "patient_name": r.extracted.patient_name,
                "patient_age": r.extracted.patient_age,
                "prescriber_name": r.extracted.prescriber_name,
                "prescription_date": r.extracted.prescription_date,
                "medications": [
                    {
                        "medication_name": m.medication_name,
                        "dosage": m.dosage,
                        "unit": m.unit,
                        "frequency": m.frequency,
                        "route": m.route,
                        "duration": m.duration,
                        "special_instructions": m.special_instructions,
                        "uncertainty_notes": m.uncertainty_notes,
                    }
                    for m in r.extracted.medications
                ],
            },
            "review": {
                "status": r.review.status.value,
                "reviewer_notes": r.review.reviewer_notes,
                "reviewed_at": str(r.review.reviewed_at) if r.review.reviewed_at else None,
            },
            "run_metadata": {
                "model_name": r.run_metadata.model_name,
                "model_version": r.run_metadata.model_version,
                "runtime": r.run_metadata.runtime.value,
                "latency_ms": r.run_metadata.latency_ms,
                "prompt_template": r.run_metadata.prompt_template,
            },
        }


_CSV_FIELDS = [
    "record_id",
    "source_file",
    "method",
    "hospital_name",
    "hospital_address",
    "patient_name",
    "patient_age",
    "prescriber_name",
    "prescription_date",
    "medication_name",
    "dosage",
    "unit",
    "frequency",
    "route",
    "duration",
    "special_instructions",
    "uncertainty_notes",
    "review_status",
    "reviewer_notes",
    "reviewed_at",
    "model_name",
    "model_version",
    "runtime",
    "latency_ms",
    "prompt_template",
]


def _base_row(r: PrescriptionRecord) -> dict:
    return {
        "record_id": r.record_id,
        "source_file": r.source_file,
        "method": r.method,
        "hospital_name": r.extracted.hospital_name,
        "hospital_address": r.extracted.hospital_address,
        "patient_name": r.extracted.patient_name,
        "patient_age": r.extracted.patient_age,
        "prescriber_name": r.extracted.prescriber_name,
        "prescription_date": r.extracted.prescription_date,
        "review_status": r.review.status.value,
        "reviewer_notes": r.review.reviewer_notes,
        "reviewed_at": str(r.review.reviewed_at) if r.review.reviewed_at else None,
        "model_name": r.run_metadata.model_name,
        "model_version": r.run_metadata.model_version,
        "runtime": r.run_metadata.runtime.value,
        "latency_ms": r.run_metadata.latency_ms,
        "prompt_template": r.run_metadata.prompt_template,
    }
