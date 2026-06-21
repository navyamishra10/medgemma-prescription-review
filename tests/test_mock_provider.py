from PIL import Image
from app.providers import MockMedGemmaProvider
from app.prompts import render_extraction_prompt


def provider() -> MockMedGemmaProvider:
    return MockMedGemmaProvider(model_version="mock-1.0")


def test_response_has_raw_text():
    resp = provider().run(render_extraction_prompt("Patient: John Doe\n1. Amoxicillin 500mg"))
    assert isinstance(resp.raw_text, str) and len(resp.raw_text) > 0


def test_latency_recorded():
    resp = provider().run(render_extraction_prompt("Patient: Jane Smith"))
    assert resp.latency_ms >= 0


def test_text_input_returns_json_fence():
    resp = provider().run(render_extraction_prompt("Patient: Jane Doe\n1. Ibuprofen 400mg"))
    assert "```json" in resp.raw_text


def test_image_only_returns_commentary():
    img = Image.new("RGB", (100, 100), color=(255, 255, 255))
    resp = provider().run(render_extraction_prompt(None), image=img)
    assert "json" in resp.raw_text.lower()


def test_parses_patient_name():
    resp = provider().run(render_extraction_prompt("Patient: Alice Brown\n1. Metformin 500mg"))
    assert "Alice" in resp.raw_text


def test_parses_hospital_name():
    text = "City General Hospital\n12 Elm Street\nPatient: John Doe\n1. Amoxicillin 500mg"
    resp = provider().run(render_extraction_prompt(text))
    assert "City General Hospital" in resp.raw_text


def test_model_name_and_version():
    resp = provider().run(render_extraction_prompt("Patient: Test\n1. Aspirin 100mg"))
    assert resp.model_name == "medgemma"
    assert resp.model_version == "mock-1.0"


def test_no_medications_returns_fallback():
    resp = provider().run(render_extraction_prompt("This is not a prescription."))
    assert "medications" in resp.raw_text
