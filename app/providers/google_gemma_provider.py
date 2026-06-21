from __future__ import annotations
import os
import time
from io import BytesIO
from typing import Optional

from PIL import Image

from .base import MedGemmaProvider, MedGemmaResponse
from app.schema import RuntimeMode

MODEL_ID = "models/gemma-4-31b-it"


class GoogleGemmaProvider(MedGemmaProvider):
    """Gemma 4 31B via Google AI Studio — free substitute for MedGemma.

    Drop-in replacement: change MODEL_ID to a MedGemma model ID once
    Vertex AI or a future Google AI Studio MedGemma endpoint is available.
    Get a free API key at https://aistudio.google.com
    """

    runtime = RuntimeMode.hosted

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_id: str = MODEL_ID,
        supports_vision: bool = False,
    ):
        from google import genai
        self.api_key = api_key or os.environ.get("GOOGLE_API_KEY")
        if not self.api_key:
            raise ValueError(
                "GOOGLE_API_KEY not set. Pass api_key= or set the "
                "GOOGLE_API_KEY environment variable. "
                "Get a free key at https://aistudio.google.com"
            )
        self.model_id = model_id
        self.supports_vision = supports_vision
        self._client = genai.Client(api_key=self.api_key)

    def run(self, prompt: str, image: Optional[Image.Image] = None) -> MedGemmaResponse:
        from google.genai import types

        start = time.perf_counter()

        if image is not None and self.supports_vision:
            buf = BytesIO()
            image.save(buf, format="PNG")
            image_part = types.Part.from_bytes(
                data=buf.getvalue(),
                mime_type="image/png",
            )
            contents = [image_part, prompt]
        else:
            # text-only: prompt already contains OCR-extracted text for image inputs
            contents = prompt

        for attempt in range(5):
            try:
                response = self._client.models.generate_content(
                    model=self.model_id,
                    contents=contents,
                )
                break
            except Exception as e:
                err = str(e)
                if attempt == 4:
                    raise
                if "429" in err or "RESOURCE_EXHAUSTED" in err:
                    # parse retry delay from error message if present
                    import re as _re
                    m = _re.search(r"retry[^\d]*(\d+)", err)
                    wait = int(m.group(1)) + 5 if m else 60
                    print(f"  [GoogleGemmaProvider] 429 rate limit hit, waiting {wait}s... (attempt {attempt+1}/5)")
                    time.sleep(wait)
                elif "503" in err or "500" in err:
                    print(f"  [GoogleGemmaProvider] server error, retrying in 15s... (attempt {attempt+1}/5)")
                    time.sleep(15)
                else:
                    raise

        raw_text = response.text
        latency_ms = (time.perf_counter() - start) * 1000
        return MedGemmaResponse(
            raw_text=raw_text,
            latency_ms=latency_ms,
            model_name="gemma",
            model_version=self.model_id,
        )

