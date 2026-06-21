import pytest
from pathlib import Path
from app.ingestion import DocumentIngestionProvider

TEXTS = Path("fixtures/texts")
IMAGES = Path("fixtures/images")


def test_load_text_file():
    doc = DocumentIngestionProvider(TEXTS).load_file(TEXTS / "sample_prescription_01.txt")
    assert doc.input_type == "text"
    assert doc.text is not None
    assert "Jane Doe" in doc.text
    assert doc.image is None


def test_load_image_file():
    doc = DocumentIngestionProvider(IMAGES).load_file(IMAGES / "sample_prescription_01.png")
    assert doc.input_type == "image"
    assert doc.image is not None
    assert doc.text is None


def test_load_all_texts():
    docs = DocumentIngestionProvider(TEXTS).load_all()
    assert len(docs) == 3
    assert all(d.input_type == "text" for d in docs)


def test_load_all_images():
    docs = DocumentIngestionProvider(IMAGES).load_all()
    assert len(docs) == 21
    assert all(d.input_type == "image" for d in docs)


def test_document_has_file_name():
    doc = DocumentIngestionProvider(TEXTS).load_file(TEXTS / "sample_prescription_02.txt")
    assert doc.file_name == "sample_prescription_02.txt"


def test_unsupported_file_raises():
    with pytest.raises(ValueError, match="Unsupported file type"):
        DocumentIngestionProvider(TEXTS).load_file("fixtures/texts/fake.xyz")


def test_load_all_skips_unsupported(tmp_path):
    (tmp_path / "rx.txt").write_text("Patient: Test\n1. Aspirin 100mg")
    (tmp_path / "notes.pdf").write_bytes(b"ignore")
    docs = DocumentIngestionProvider(tmp_path).load_all()
    assert len(docs) == 1
    assert docs[0].file_name == "rx.txt"
