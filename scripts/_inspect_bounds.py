"""Find and report shapes outside slide bounds on slide 13."""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from pptx import Presentation
from pptx.util import Emu, Inches

prs = Presentation("docs/MedGemma_Prescription_Review.pptx")

SW = prs.slide_width   # 13.33"
SH = prs.slide_height  # 7.5"

print(f"Slide width  : {SW.inches:.4f}\" ({int(SW)} EMU)")
print(f"Slide height : {SH.inches:.4f}\" ({int(SH)} EMU)")
print()

for slide_idx, slide in enumerate(prs.slides, 1):
    problems = []
    for s in slide.shapes:
        if s.left is None:
            continue
        l, t, w, h = s.left, s.top, s.width, s.height
        r = l + w
        b = t + h
        issues = []
        if l < -Emu(50000):    issues.append(f"left={Inches(l/914400):.3f}\" < 0")
        if t < -Emu(50000):    issues.append(f"top={Inches(t/914400):.3f}\" < 0")
        if r > SW + Emu(50000): issues.append(f"right={r/914400:.3f}\" > slide_width {SW.inches:.3f}\"")
        if b > SH + Emu(50000): issues.append(f"bottom={b/914400:.3f}\" > slide_height {SH.inches:.3f}\"")
        if issues:
            txt = ""
            if s.has_text_frame:
                for p in s.text_frame.paragraphs:
                    txt = p.text.strip()
                    if txt:
                        break
            problems.append((s.shape_id, issues, txt[:60]))

    if problems:
        print(f"Slide {slide_idx:02d}  — {len(problems)} out-of-bounds shape(s):")
        for sid, issues, txt in problems:
            print(f"  shape_id={sid}  text='{txt}'")
            for iss in issues:
                print(f"    {iss}")
        print()

print("Done.")
