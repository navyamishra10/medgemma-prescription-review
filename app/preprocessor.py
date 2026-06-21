from __future__ import annotations
import os
from dataclasses import dataclass
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# Tesseract needs the image long-side to be ~2400px for reliable accuracy.
_TARGET_LONG_SIDE = 2400


def ocr_image(image: Image.Image) -> str:
    """Extract text from a prescription image using Tesseract OCR.

    Pipeline:
      1. Grayscale + scale to target resolution
      2. Median denoise  →  unsharp-mask sharpen
      3. Otsu adaptive binarisation (numpy) — better than fixed threshold for
         uneven phone-photo lighting
      4. Run Tesseract with PSM 6, 4, and 3; keep the result with the most text
    Falls back gracefully if numpy is absent.
    """
    try:
        import pytesseract
        if os.path.exists(TESSERACT_PATH):
            pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH

        img = image.convert("L")

        # Scale so the longest side reaches the target (upscale only)
        w, h = img.size
        long_side = max(w, h)
        if long_side < _TARGET_LONG_SIDE:
            scale = _TARGET_LONG_SIDE / long_side
            img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)

        # Remove salt-and-pepper noise before sharpening
        img = img.filter(ImageFilter.MedianFilter(size=3))

        # Sharpen edges so thin strokes survive binarisation
        img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=150, threshold=3))

        # Otsu's binarisation — computes the globally optimal threshold from the
        # image histogram rather than using a hardcoded value.
        threshold = _otsu_threshold(img)
        img = img.point(lambda p: 0 if p < threshold else 255)

        # Try three PSM modes; keep whichever yields the most text content.
        # PSM 6 = single uniform block, PSM 4 = variable-size columns,
        # PSM 3 = fully automatic page segmentation.
        best = ""
        for psm in (6, 4, 3):
            try:
                candidate = pytesseract.image_to_string(
                    img, config=f"--psm {psm} --oem 1"
                )
            except Exception:
                # OEM 1 (LSTM) might be unavailable; fall back to OEM 3
                try:
                    candidate = pytesseract.image_to_string(
                        img, config=f"--psm {psm} --oem 3"
                    )
                except Exception:
                    continue
            if len(candidate.strip()) > len(best.strip()):
                best = candidate

        return _clean_ocr(best)
    except ImportError:
        raise RuntimeError("pytesseract not installed. Run: pip install pytesseract")
    except Exception:
        return ""


def _otsu_threshold(img: Image.Image) -> int:
    """Return the Otsu optimal binarisation threshold for a grayscale image."""
    try:
        import numpy as np
        arr = np.asarray(img, dtype=np.int32)
        hist = np.bincount(arr.ravel(), minlength=256).astype(np.float64)
        total = arr.size
        cumw = hist.cumsum()
        cumv = (hist * np.arange(256, dtype=np.float64)).cumsum()
        best_t, best_score = 128, -1.0
        for t in range(1, 255):
            wb = cumw[t]
            wf = total - wb
            if wb == 0 or wf == 0:
                continue
            mb = cumv[t] / wb
            mf = (cumv[-1] - cumv[t]) / wf
            score = wb * wf * (mb - mf) ** 2
            if score > best_score:
                best_score = score
                best_t = t
        return int(best_t)
    except ImportError:
        return 128  # numpy not available — fall back to midpoint


def _clean_ocr(text: str) -> str:
    lines = []
    for line in text.splitlines():
        line = line.strip()
        # drop lines that are pure noise (very short or only symbols)
        if len(line) < 2:
            continue
        if all(c in r"|-_=~#*^<>" for c in line):
            continue
        lines.append(line)
    return "\n".join(lines)


@dataclass
class PreprocessConfig:
    """Tuning knobs for ImagePreprocessor. Defaults balance quality vs. token cost."""

    max_width: int = 1024
    max_height: int = 1280
    grayscale: bool = False
    enhance_contrast: float = 1.3
    enhance_brightness: float = 1.1
    autocontrast: bool = True


class ImagePreprocessor:
    """Prepares prescription images for model input: resize, contrast, optional grayscale."""

    def __init__(self, config: PreprocessConfig | None = None):
        self.config = config or PreprocessConfig()

    def process(self, image: Image.Image) -> Image.Image:
        """Apply the configured preprocessing pipeline and return the result."""
        img = image.convert("RGB")
        img = self._resize(img)
        if self.config.autocontrast:
            img = ImageOps.autocontrast(img, cutoff=1)
        if self.config.enhance_contrast != 1.0:
            img = ImageEnhance.Contrast(img).enhance(self.config.enhance_contrast)
        if self.config.enhance_brightness != 1.0:
            img = ImageEnhance.Brightness(img).enhance(self.config.enhance_brightness)
        if self.config.grayscale:
            img = ImageOps.grayscale(img).convert("RGB")
        return img

    def _resize(self, img: Image.Image) -> Image.Image:
        w, h = img.size
        max_w = self.config.max_width
        max_h = self.config.max_height
        if w <= max_w and h <= max_h:
            return img
        scale = min(max_w / w, max_h / h)
        new_size = (int(w * scale), int(h * scale))
        return img.resize(new_size, Image.LANCZOS)
