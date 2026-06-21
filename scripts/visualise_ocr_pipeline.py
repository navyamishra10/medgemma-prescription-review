"""
Visualise every stage of the OCR preprocessing pipeline.
Saves one image per stage into docs/ocr_stages/ so you can
open them side by side and see exactly what each step does.
"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from pathlib import Path
from PIL import Image, ImageFilter, ImageEnhance, ImageOps, ImageDraw, ImageFont

INPUT  = Path("fixtures/images/sample_prescription_10.png")
OUTDIR = Path("docs/ocr_stages")
OUTDIR.mkdir(parents=True, exist_ok=True)

TARGET_LONG_SIDE = 2400

# ── helper: add a label banner at the bottom of an image ──────────────────────
def labelled(img: Image.Image, label: str, sub: str = "") -> Image.Image:
    """Add a dark footer with step name so the saved file is self-explanatory."""
    W, H    = img.size
    BANNER  = 60
    canvas  = Image.new("RGB", (W, H + BANNER), (30, 30, 30))
    # paste the stage image (convert so we can always paste into RGB canvas)
    canvas.paste(img.convert("RGB"), (0, 0))
    draw = ImageDraw.Draw(canvas)
    try:
        font_big = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 20)
        font_sm  = ImageFont.truetype("C:/Windows/Fonts/arial.ttf",   14)
    except Exception:
        font_big = ImageFont.load_default()
        font_sm  = font_big
    draw.text((12, H + 6),  label, fill=(255, 220, 80),  font=font_big)
    draw.text((12, H + 32), sub,   fill=(180, 180, 180), font=font_sm)
    return canvas


# ── Stage 0: Original image ───────────────────────────────────────────────────
print("Loading original image...")
original = Image.open(INPUT)
print(f"  Size: {original.size}  Mode: {original.mode}")
labelled(original,
         "Stage 0: Original Image",
         f"As loaded from disk  |  Size: {original.size[0]}x{original.size[1]}px  Mode: {original.mode}"
).save(OUTDIR / "stage_0_original.png")


# ── Part A: ImagePreprocessor (model input cleaning) ──────────────────────────
print("\n-- Part A: ImagePreprocessor --")

# A1: RGB conversion
img_rgb = original.convert("RGB")
labelled(img_rgb,
         "Stage A1: Convert to RGB",
         "Ensures consistent 3-channel format before any enhancement"
).save(OUTDIR / "stage_A1_rgb.png")

# A2: Resize (max 1024x1280)
def resize_max(img, max_w=1024, max_h=1280):
    w, h = img.size
    if w <= max_w and h <= max_h:
        return img
    scale = min(max_w / w, max_h / h)
    return img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)

img_resized = resize_max(img_rgb)
print(f"  Resized: {img_rgb.size} -> {img_resized.size}")
labelled(img_resized,
         "Stage A2: Resize  (max 1024x1280)",
         f"Pillow LANCZOS  |  {img_rgb.size[0]}x{img_rgb.size[1]} -> {img_resized.size[0]}x{img_resized.size[1]}px"
).save(OUTDIR / "stage_A2_resized.png")

# A3: AutoContrast
img_ac = ImageOps.autocontrast(img_resized, cutoff=1)
labelled(img_ac,
         "Stage A3: AutoContrast  (cutoff=1%)",
         "Clips 1% of histogram extremes, stretches remaining range"
).save(OUTDIR / "stage_A3_autocontrast.png")

# A4: Contrast enhance x1.3
img_contrast = ImageEnhance.Contrast(img_ac).enhance(1.3)
labelled(img_contrast,
         "Stage A4: Contrast x1.3",
         "Text goes darker, background goes lighter"
).save(OUTDIR / "stage_A4_contrast.png")

# A5: Brightness x1.1
img_bright = ImageEnhance.Brightness(img_contrast).enhance(1.1)
labelled(img_bright,
         "Stage A5: Brightness x1.1",
         "Slight overall brightening -- Part A complete (model input image)"
).save(OUTDIR / "stage_A5_brightness_partA_done.png")


# ── Part B: ocr_image() pipeline ──────────────────────────────────────────────
print("\n-- Part B: ocr_image() --")

# B1: Grayscale (from original, not from Part A -- ocr_image works on raw image)
img_gray = original.convert("L")
labelled(img_gray,
         "Stage B1: Grayscale (L mode)",
         "Colour removed -- only luminance remains"
).save(OUTDIR / "stage_B1_grayscale.png")

# B2: Scale to 2400px long side
w, h = img_gray.size
long_side = max(w, h)
if long_side < TARGET_LONG_SIDE:
    scale = TARGET_LONG_SIDE / long_side
    img_scaled = img_gray.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
else:
    img_scaled = img_gray
print(f"  OCR scale: {img_gray.size} -> {img_scaled.size}")
labelled(img_scaled,
         "Stage B2: Scale to 2400px long side",
         f"Tesseract needs high resolution  |  {img_gray.size[0]}x{img_gray.size[1]} -> {img_scaled.size[0]}x{img_scaled.size[1]}px"
).save(OUTDIR / "stage_B2_scaled_2400.png")

# B3: MedianFilter denoising
img_denoised = img_scaled.filter(ImageFilter.MedianFilter(size=3))
labelled(img_denoised,
         "Stage B3: MedianFilter(3) -- Denoise",
         "3x3 median kernel removes salt-and-pepper noise without blurring edges"
).save(OUTDIR / "stage_B3_denoised.png")

# B4: UnsharpMask sharpening
img_sharp = img_denoised.filter(ImageFilter.UnsharpMask(radius=2, percent=150, threshold=3))
labelled(img_sharp,
         "Stage B4: UnsharpMask  (radius=2, percent=150, threshold=3)",
         "Sharpens letter edges -- thin pen strokes become crisp"
).save(OUTDIR / "stage_B4_sharpened.png")

# B5: Otsu binarisation
def otsu_threshold(img):
    try:
        import numpy as np
        arr  = np.asarray(img, dtype=np.int32)
        hist = np.bincount(arr.ravel(), minlength=256).astype(np.float64)
        total = arr.size
        cumw  = hist.cumsum()
        cumv  = (hist * np.arange(256, dtype=np.float64)).cumsum()
        best_t, best_score = 128, -1.0
        for t in range(1, 255):
            wb = cumw[t]; wf = total - wb
            if wb == 0 or wf == 0: continue
            mb = cumv[t] / wb
            mf = (cumv[-1] - cumv[t]) / wf
            score = wb * wf * (mb - mf) ** 2
            if score > best_score:
                best_score = score
                best_t = t
        return int(best_t)
    except ImportError:
        return 128

threshold = otsu_threshold(img_sharp)
print(f"  Otsu threshold computed: {threshold}")
img_binary = img_sharp.point(lambda p: 0 if p < threshold else 255)
labelled(img_binary,
         f"Stage B5: Otsu Binarisation  (threshold={threshold})",
         f"Pixels < {threshold} -> black (text)  |  Pixels >= {threshold} -> white (background)"
).save(OUTDIR / "stage_B5_binary_otsu.png")


# ── Run Tesseract on the final binary image ───────────────────────────────────
print("\n-- Running Tesseract OCR --")
try:
    import pytesseract, os
    TESS = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    if os.path.exists(TESS):
        pytesseract.pytesseract.tesseract_cmd = TESS

    results = {}
    for psm in (6, 4, 3):
        try:
            text = pytesseract.image_to_string(img_binary, config=f"--psm {psm} --oem 1")
        except Exception:
            text = pytesseract.image_to_string(img_binary, config=f"--psm {psm} --oem 3")
        results[psm] = text.strip()
        print(f"  PSM {psm}: {len(text.strip())} chars")

    best_psm = max(results, key=lambda k: len(results[k]))
    best_text = results[best_psm]
    print(f"  Best PSM: {best_psm}  ({len(best_text)} chars kept)")

    # Save OCR result as a text file
    ocr_out = OUTDIR / "stage_B6_ocr_output.txt"
    ocr_out.write_text(
        f"Best PSM: {best_psm}\n"
        f"Characters extracted: {len(best_text)}\n"
        f"{'='*60}\n"
        f"{best_text}",
        encoding="utf-8"
    )
    print(f"  OCR text saved to: {ocr_out}")

    # Save comparison of all 3 PSM results
    (OUTDIR / "stage_B6_all_psm_comparison.txt").write_text(
        "\n".join([
            f"PSM {psm} ({len(results[psm])} chars):\n{'='*40}\n{results[psm]}\n"
            for psm in (6, 4, 3)
        ]),
        encoding="utf-8"
    )

except ImportError:
    print("  pytesseract not available -- skipping OCR text output")


# ── Summary ───────────────────────────────────────────────────────────────────
print(f"\nAll stage images saved to: {OUTDIR.resolve()}")
print()
print("Files saved:")
for f in sorted(OUTDIR.iterdir()):
    size_kb = round(f.stat().st_size / 1024, 1)
    print(f"  {f.name:<50} {size_kb} KB")
