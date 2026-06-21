from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from typing import Optional
from PIL import Image


SUPPORTED_TEXT = {".txt"}
SUPPORTED_IMAGE = {".png", ".jpg", ".jpeg", ".tiff", ".bmp"}


@dataclass
class Document:
    """A single ingested prescription document, either text or image."""

    file_path: str
    file_name: str
    input_type: str  # "text" or "image"
    text: Optional[str] = None
    image: Optional[Image.Image] = None


class DocumentIngestionProvider:
    """Loads prescription documents from a folder, routing by file extension."""

    def __init__(self, folder: str | Path):
        self.folder = Path(folder)

    def load_all(self) -> list[Document]:
        """Load all supported files from the folder, skipping unreadable files with a warning."""
        docs = []
        for path in sorted(self.folder.iterdir()):
            if path.suffix.lower() in (SUPPORTED_TEXT | SUPPORTED_IMAGE):
                try:
                    docs.append(self._load(path))
                except Exception as e:
                    print(f"Warning: skipping {path.name}: {e}")
        return docs

    def load_file(self, file_path: str | Path) -> Document:
        """Load a single file by path."""
        return self._load(Path(file_path))

    def _load(self, path: Path) -> Document:
        suffix = path.suffix.lower()
        if suffix in SUPPORTED_TEXT:
            return Document(
                file_path=str(path),
                file_name=path.name,
                input_type="text",
                text=path.read_text(encoding="utf-8"),
            )
        if suffix in SUPPORTED_IMAGE:
            return Document(
                file_path=str(path),
                file_name=path.name,
                input_type="image",
                image=Image.open(path).convert("RGB"),
            )
        raise ValueError(f"Unsupported file type: {suffix}")
