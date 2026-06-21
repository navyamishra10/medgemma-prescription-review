"""Detailed position/size dump of every shape on slide 16."""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from pptx import Presentation
from pptx.util import Inches

prs = Presentation("docs/MedGemma_Prescription_Review.pptx")
slide = prs.slides[15]   # 0-indexed → slide 16

SW = prs.slide_width.inches
SH = prs.slide_height.inches

print(f"Slide 16  |  {len(slide.shapes)} shapes")
print(f"Slide size: {SW:.2f}\" x {SH:.2f}\"")
print()
print(f"{'ID':>4}  {'left':>7}  {'top':>7}  {'right':>7}  {'bottom':>7}  {'width':>7}  {'height':>7}  text")
print("-" * 100)

for s in sorted(slide.shapes, key=lambda x: (x.top or 0, x.left or 0)):
    if s.left is None:
        continue
    l = s.left  / 914400
    t = s.top   / 914400
    w = s.width / 914400
    h = s.height/ 914400
    r = l + w
    b = t + h
    text = ""
    if s.has_text_frame:
        for p in s.text_frame.paragraphs:
            line = p.text.strip()
            if line:
                text = line[:70]
                break
    overflow = " *** OVERFLOW" if r > SW + 0.05 or b > SH + 0.05 else ""
    print(f"{s.shape_id:>4}  {l:>7.3f}\"  {t:>7.3f}\"  {r:>7.3f}\"  {b:>7.3f}\"  {w:>7.3f}\"  {h:>7.3f}\"  {text}{overflow}")
