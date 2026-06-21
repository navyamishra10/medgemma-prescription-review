"""Inspect the generated PPT and report per-slide content."""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from pptx import Presentation

prs = Presentation("docs/MedGemma_Prescription_Review.pptx")
print(f"Total slides : {len(prs.slides)}")
print(f"Slide size   : {prs.slide_width.inches:.2f}\" x {prs.slide_height.inches:.2f}\"")

SHAPE_TYPES = {1: "rect", 3: "pic", 6: "textbox", 9: "connector", 17: "auto-shape"}

for idx, slide in enumerate(prs.slides, 1):
    texts = []
    shape_counts = {}
    clipped = 0
    for shape in slide.shapes:
        st = SHAPE_TYPES.get(shape.shape_type, str(shape.shape_type))
        shape_counts[st] = shape_counts.get(st, 0) + 1

        if shape.has_text_frame:
            for para in shape.text_frame.paragraphs:
                line = para.text.strip()
                if line:
                    texts.append(line)

        # Check text is not clipped outside slide bounds
        if hasattr(shape, "left") and shape.left is not None:
            from pptx.util import Emu
            if shape.left < 0 or shape.top < 0:
                clipped += 1
            if (shape.left + shape.width) > prs.slide_width + Emu(10000):
                clipped += 1
            if (shape.top + shape.height) > prs.slide_height + Emu(10000):
                clipped += 1

    shapes_str = ", ".join(f"{v}x{k}" for k, v in shape_counts.items())
    print(f"\n{'='*60}")
    print(f"Slide {idx:02d}  |  {len(slide.shapes)} shapes ({shapes_str})")
    if clipped:
        print(f"  *** {clipped} shape(s) potentially outside slide bounds ***")
    for t in texts[:15]:
        print(f"  >> {t[:100]}")
    if len(texts) > 15:
        print(f"  ... +{len(texts)-15} more text items")
