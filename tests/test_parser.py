import json
from app.parser import parse_extraction_response
from app.providers import MockMedGemmaProvider
from app.prompts import render_extraction_prompt


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------

def make_json_fence(data: dict) -> str:
    return f"```json\n{json.dumps(data)}\n```"


def valid_extraction_data(**overrides) -> dict:
    base = {
        "hospital_name": "City General Hospital",
        "hospital_address": "12 Elm Street",
        "patient_name": "Jane Doe",
        "prescriber_name": "Dr. Alan Smith",
        "prescription_date": "2024-03-15",
        "medications": [
            {
                "medication_name": "Amoxicillin",
                "dosage": "500",
                "unit": "mg",
                "frequency": "Three times daily",
                "route": "Oral",
                "duration": "7 days",
                "special_instructions": "Take with food",
                "uncertainty_notes": None,
            }
        ],
    }
    base.update(overrides)
    return base


# ------------------------------------------------------------------
# Happy path — fenced JSON
# ------------------------------------------------------------------

def test_parse_json_fence():
    raw = make_json_fence(valid_extraction_data())
    result = parse_extraction_response(raw)
    assert result.success
    assert result.extraction.patient_name == "Jane Doe"
    assert result.error is None


def test_parse_hospital_fields():
    raw = make_json_fence(valid_extraction_data())
    result = parse_extraction_response(raw)
    assert result.extraction.hospital_name == "City General Hospital"
    assert result.extraction.hospital_address == "12 Elm Street"


def test_parse_medication_fields():
    raw = make_json_fence(valid_extraction_data())
    result = parse_extraction_response(raw)
    med = result.extraction.medications[0]
    assert med.medication_name == "Amoxicillin"
    assert med.dosage == "500"
    assert med.unit == "mg"


# ------------------------------------------------------------------
# Commentary-wrapped JSON (image-only mock output shape)
# ------------------------------------------------------------------

def test_parse_commentary_wrapped():
    data = valid_extraction_data()
    raw = f"Analyzing image...\n\n```json\n{json.dumps(data)}\n```\n\nNote: Human review required."
    result = parse_extraction_response(raw)
    assert result.success
    assert result.extraction.patient_name == "Jane Doe"


# ------------------------------------------------------------------
# Bare JSON (no fences)
# ------------------------------------------------------------------

def test_parse_bare_json():
    raw = json.dumps(valid_extraction_data())
    result = parse_extraction_response(raw)
    assert result.success
    assert result.extraction.prescriber_name == "Dr. Alan Smith"


# ------------------------------------------------------------------
# Normalization — medications as dict instead of list
# ------------------------------------------------------------------

def test_medications_dict_normalized():
    data = valid_extraction_data()
    data["medications"] = {
        "0": data["medications"][0],
    }
    raw = make_json_fence(data)
    result = parse_extraction_response(raw)
    assert result.success
    assert len(result.extraction.medications) == 1


# ------------------------------------------------------------------
# Failure cases — should return success=False, never raise
# ------------------------------------------------------------------

def test_no_json_returns_failure():
    result = parse_extraction_response("This is just plain text with no JSON.")
    assert not result.success
    assert result.error is not None


def test_malformed_json_returns_failure():
    result = parse_extraction_response("```json\n{bad json here\n```")
    assert not result.success
    assert "JSON decode error" in result.error


def test_failure_returns_empty_extraction():
    result = parse_extraction_response("no json here")
    assert not result.success
    assert result.extraction.patient_name is None
    assert result.extraction.medications == []


# ------------------------------------------------------------------
# Round-trip: mock provider output -> parser
# ------------------------------------------------------------------

def test_mock_provider_output_parses():
    text = "City General Hospital\nPatient: Jane Doe\nDate: 2024-03-15\n1. Amoxicillin 500mg"
    prompt = render_extraction_prompt(text)
    resp = MockMedGemmaProvider().run(prompt)
    result = parse_extraction_response(resp.raw_text)
    assert result.success
    assert len(result.extraction.medications) >= 1


def test_mock_image_only_output_parses():
    from PIL import Image
    img = Image.new("RGB", (100, 100))
    prompt = render_extraction_prompt(None)
    resp = MockMedGemmaProvider().run(prompt, image=img)
    result = parse_extraction_response(resp.raw_text)
    assert result.success
