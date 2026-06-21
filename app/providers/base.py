from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional
from PIL import Image

from app.schema import RuntimeMode


@dataclass
class MedGemmaResponse:
    raw_text: str
    latency_ms: float = 0.0
    model_name: str = "medgemma"
    model_version: Optional[str] = None


class MedGemmaProvider(ABC):
    """Abstract base for all MedGemma serving backends."""

    runtime: RuntimeMode = RuntimeMode.mock

    @abstractmethod
    def run(self, prompt: str, image: Optional[Image.Image] = None) -> MedGemmaResponse:
        """Run inference and return the raw model response."""
        ...
