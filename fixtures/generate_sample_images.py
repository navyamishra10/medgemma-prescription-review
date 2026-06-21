"""
Generates fake handwritten-style prescription PNG images for testing.
Uses Pillow only — no real patient data.
"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
import random
import os

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "images")
WIDTH, HEIGHT = 800, 1100
PAPER_COLOR = (250, 245, 235)
INK_COLORS = [
    (15, 25, 90),
    (10, 20, 75),
    (25, 35, 100),
    (5, 15, 60),
]


def get_font(size: int) -> ImageFont.ImageFont:
    candidates = [
        "segoepr.ttf",
        "segoeprb.ttf",
        "comic.ttf",
        "comicbd.ttf",
        "arial.ttf",
        "calibri.ttf",
    ]
    for name in candidates:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def paper_texture(img: Image.Image) -> Image.Image:
    noise = Image.effect_noise(img.size, 10)
    noise = noise.convert("RGB")
    blended = Image.blend(img.convert("RGB"), noise, alpha=0.03)
    enhancer = ImageEnhance.Contrast(blended)
    return enhancer.enhance(1.05)


def add_paper_creases(img: Image.Image) -> Image.Image:
    draw = ImageDraw.Draw(img)
    for _ in range(random.randint(2, 4)):
        x1 = random.randint(0, WIDTH)
        y1 = random.randint(0, HEIGHT)
        x2 = x1 + random.randint(-200, 200)
        y2 = y1 + random.randint(100, 400)
        opacity = random.randint(180, 210)
        draw.line([(x1, y1), (x2, y2)], fill=(opacity, opacity, opacity - 10), width=1)
    return img


def add_ruled_lines(draw: ImageDraw.ImageDraw, y_start: int, y_end: int, spacing: int = 34):
    y = y_start
    while y < y_end:
        draw.line([(40, y), (760, y)], fill=(200, 210, 230), width=1)
        y += spacing


def wobbly_text(draw: ImageDraw.ImageDraw, x: int, y: int, text: str, font,
                color, wobble: int = 3, opacity_range=(180, 240), slant: float = 0.0):
    for char in text:
        dy = random.randint(-wobble, wobble)
        dx = random.randint(-1, 1)
        alpha = random.randint(*opacity_range)
        ink = color + (alpha,)
        char_img = Image.new("RGBA", (60, 60), (0, 0, 0, 0))
        char_draw = ImageDraw.Draw(char_img)
        char_draw.text((0, 0), char, font=font, fill=ink)
        if slant:
            import math
            char_img = char_img.transform(
                char_img.size,
                Image.AFFINE,
                (1, slant, 0, 0, 1, 0),
                resample=Image.BILINEAR,
            )
        draw._image.paste(char_img, (x + dx, y + dy), char_img)
        bbox = font.getbbox(char)
        x += max((bbox[2] - bbox[0]) + random.randint(0, 2), 6)


def make_rgba_canvas():
    img = Image.new("RGBA", (WIDTH, HEIGHT), PAPER_COLOR + (255,))
    return img


def draw_hospital_header(draw: ImageDraw.ImageDraw, name: str, address: str, phone: str) -> int:
    """Draws printed hospital letterhead at top. Returns y offset after header."""
    hosp_font  = get_font(24)
    small_font = get_font(15)
    hosp_ink   = (60, 30, 120)

    # Hospital name centred
    bbox = hosp_font.getbbox(name)
    text_w = bbox[2] - bbox[0]
    x = (WIDTH - text_w) // 2
    draw.text((x, 18), name, font=hosp_font, fill=hosp_ink)

    # Address + phone centred below
    bbox2 = small_font.getbbox(address)
    x2 = (WIDTH - (bbox2[2] - bbox2[0])) // 2
    draw.text((x2, 50), address, font=small_font, fill=(100, 90, 140))

    bbox3 = small_font.getbbox(phone)
    x3 = (WIDTH - (bbox3[2] - bbox3[0])) // 2
    draw.text((x3, 68), phone, font=small_font, fill=(100, 90, 140))

    # Thick divider
    draw.line([(40, 92), (760, 92)], fill=(120, 100, 180), width=2)
    draw.line([(40, 96), (760, 96)], fill=(180, 170, 210), width=1)

    return 105   # y position where body content should start


# ---------- Prescription 01 — clean printed style ----------

def draw_prescription_01(img: Image.Image):
    draw = ImageDraw.Draw(img)
    add_ruled_lines(draw, 210, HEIGHT - 100, spacing=36)

    title_font = get_font(28)
    body_font = get_font(21)
    small_font = get_font(17)
    sig_font = get_font(24)

    ink = random.choice(INK_COLORS)

    y0 = draw_hospital_header(draw,
        "City General Hospital",
        "12 Elm Street, Springfield, IL 62701",
        "Tel: (217) 555-0192")

    wobbly_text(draw, 60, y0, "PRESCRIPTION", title_font, ink, wobble=1, opacity_range=(210, 240))
    draw.line([(50, y0 + 42), (750, y0 + 42)], fill=(160, 170, 200), width=2)

    fields = [
        ("Patient :", "Jane Doe",                     y0 + 58),
        ("Date    :", "2024-03-15",                   y0 + 93),
        ("Dr.     :", "Alan Smith MD  Lic# MD-204811", y0 + 128),
    ]
    label_ink = (70, 70, 130)
    for label, value, y in fields:
        wobbly_text(draw, 55, y, label, small_font, label_ink, wobble=1, opacity_range=(200, 230))
        wobbly_text(draw, 210, y, value, body_font, ink, wobble=2, opacity_range=(190, 240))

    sep_y = y0 + 168
    draw.line([(50, sep_y), (750, sep_y)], fill=(160, 170, 200), width=1)
    wobbly_text(draw, 55, sep_y + 10, "Medications:", body_font, ink, wobble=1)

    meds = [
        ("1.", "Amoxicillin 500 mg",
         "Sig: Three times daily x 7 days",
         "Take with food. Complete the full course."),
        ("2.", "Ibuprofen 400 mg",
         "Sig: Every 6 hours as needed x 5 days",
         "Do not exceed 4 doses in 24 hours."),
    ]
    y = sep_y + 52
    for num, name, sig, note in meds:
        wobbly_text(draw, 65, y, num, body_font, ink, wobble=1)
        wobbly_text(draw, 95, y, name, body_font, ink, wobble=2, opacity_range=(200, 245))
        y += 34
        wobbly_text(draw, 105, y, sig, small_font, (40, 40, 110), wobble=2)
        y += 27
        wobbly_text(draw, 105, y, note, small_font, (90, 90, 120), wobble=1, opacity_range=(160, 200))
        y += 42

    draw.line([(50, y + 15), (750, y + 15)], fill=(160, 170, 200), width=1)
    wobbly_text(draw, 55, y + 28, "Signature:", small_font, label_ink, wobble=1)
    wobbly_text(draw, 190, y + 22, "Dr. Alan Smith", sig_font, ink, wobble=3, opacity_range=(180, 230))


# ---------- Prescription 02 — abbreviation heavy ----------

def draw_prescription_02(img: Image.Image):
    draw = ImageDraw.Draw(img)
    add_ruled_lines(draw, 180, HEIGHT - 100, spacing=34)

    body_font = get_font(20)
    small_font = get_font(16)
    tiny_font = get_font(14)
    sig_font = get_font(23)

    ink = random.choice(INK_COLORS)
    label_ink = (80, 70, 140)

    y0 = draw_hospital_header(draw,
        "Riverside Medical Clinic",
        "88 Oak Avenue, Suite 4, Denver, CO 80203",
        "Tel: (303) 555-0147  Fax: (303) 555-0148")

    header = [
        "Pt: R. Patel          DOB: 11/02/1985",
        "Rx Date: 03/20/2024",
        "Dr: B. Nguyen MD      NPI: 1234567890",
    ]
    y = y0
    for line in header:
        wobbly_text(draw, 55, y, line, body_font, ink, wobble=2)
        y += 36

    draw.line([(50, y + 5), (750, y + 5)], fill=(150, 160, 190), width=2)
    wobbly_text(draw, 55, y + 18, "Rx:", body_font, ink, wobble=1)

    meds = [
        ("1.", "Metformin HCl 500mg", "1 tab PO BID w/ meals", "Disp: #60    Refills: 2"),
        ("2.", "Lisinopril 10mg",     "1 tab PO QD AM",        "Disp: #30    Refills: 3"),
        ("3.", "Atorvastatin 20mg",   "1 tab PO QHS",          "Disp: #30    Refills: 3"),
    ]
    y = y + 58
    for num, name, sig, disp in meds:
        wobbly_text(draw, 65, y, num, body_font, ink, wobble=1)
        wobbly_text(draw, 95, y, name, body_font, ink, wobble=2, opacity_range=(195, 245))
        y += 30
        wobbly_text(draw, 108, y, f"Sig: {sig}", small_font, (40, 40, 110), wobble=2)
        y += 24
        wobbly_text(draw, 108, y, disp, tiny_font, (90, 90, 120), wobble=1)
        y += 38

    draw.line([(50, y + 8), (750, y + 8)], fill=(150, 160, 190), width=1)
    wobbly_text(draw, 55, y + 22, "Substitution permitted.", tiny_font, label_ink, wobble=1)
    wobbly_text(draw, 55, y + 50, "/s/ B. Nguyen MD", sig_font, ink, wobble=3, opacity_range=(175, 225))


# ---------- Prescription 03 — messy rushed handwriting ----------

def draw_prescription_03(img: Image.Image):
    draw = ImageDraw.Draw(img)
    add_ruled_lines(draw, 155, HEIGHT - 80, spacing=38)

    body_font = get_font(23)
    small_font = get_font(18)
    sig_font = get_font(28)

    ink = (18, 10, 60)

    y0 = draw_hospital_header(draw,
        "St. Luke's Family Practice",
        "45 Maple Road, Austin, TX 78701",
        "Tel: (512) 555-0283")

    wobbly_text(draw, 55, y0,      "Patient: Mary Wilson", body_font, ink, wobble=5,
                opacity_range=(165, 225), slant=-0.18)
    wobbly_text(draw, 55, y0 + 38, "DOB: 14 Jul 1990",    small_font, ink, wobble=4,
                opacity_range=(155, 215), slant=-0.15)
    wobbly_text(draw, 55, y0 + 68, "Date: 18 March 2024", small_font, ink, wobble=4,
                opacity_range=(160, 220), slant=-0.16)
    wobbly_text(draw, 55, y0 + 98, "Dr: C. Wilson  MD",   small_font, ink, wobble=5,
                opacity_range=(150, 210), slant=-0.14)

    draw.line([(45, y0 + 135), (755, y0 + 135)], fill=(140, 140, 170), width=1)
    wobbly_text(draw, 55, y0 + 145, "Medications:", body_font, ink, wobble=3, slant=-0.14)

    meds = [
        ("1.", "Azithromycin  250 mg",
         "One tab by mouth daily x 5 days",
         "Disp: #5     No refills",
         "Note: Patient allergic to Penicillin"),
        ("2.", "Cetirizine  10 mg",
         "One tab by mouth daily as needed",
         "Disp: #30    Refills: 1",
         ""),
    ]
    y = y0 + 192
    for parts in meds:
        num, name, sig, disp, note = parts
        wobbly_text(draw, 60, y, num, body_font, ink, wobble=4, slant=-0.16)
        wobbly_text(draw, 90, y, name, body_font, ink, wobble=5,
                    opacity_range=(175, 230), slant=-0.17)
        y += 38
        wobbly_text(draw, 105, y, sig, small_font, (30, 30, 90), wobble=5, slant=-0.15)
        y += 30
        wobbly_text(draw, 105, y, disp, small_font, (70, 70, 110), wobble=4, slant=-0.13)
        y += 28
        if note:
            wobbly_text(draw, 105, y, note, small_font, (110, 40, 40), wobble=4, slant=-0.15)
            y += 28
        y += 28

    draw.line([(45, y + 20), (500, y + 20)], fill=(140, 140, 170), width=1)
    wobbly_text(draw, 55, y + 32, "Dr. C. Wilson", sig_font, ink, wobble=6,
                opacity_range=(155, 210), slant=-0.22)


# ---------- Runner ----------

def make_image(draw_fn, filename: str, rotation: float = 0.0):
    img = make_rgba_canvas()
    img = paper_texture(img)
    img = add_paper_creases(img)
    draw_fn(img)
    img = img.filter(ImageFilter.GaussianBlur(radius=0.5))
    img = img.convert("RGB")
    if rotation:
        img = img.rotate(rotation, fillcolor=PAPER_COLOR, expand=False)
    out_path = os.path.join(OUTPUT_DIR, filename)
    img.save(out_path, dpi=(150, 150))
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    random.seed(42)
    make_image(draw_prescription_01, "sample_prescription_01.png", rotation=0.8)
    make_image(draw_prescription_02, "sample_prescription_02.png", rotation=-1.2)
    make_image(draw_prescription_03, "sample_prescription_03.png", rotation=1.5)
    print("Done. 3 images generated.")
