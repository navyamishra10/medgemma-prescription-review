"""
Generate synthetic prescription PNG images designed for clean OCR output.
Saves to fixtures/images/ as sample_prescription_10.png … 21.png
"""
from __future__ import annotations
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FONT_DIR   = Path(r"C:\Windows\Fonts")
OUT_DIR    = Path("fixtures/images")
W, H       = 900, 1200          # px — A4-ish proportion at ~96 dpi
BG         = (255, 255, 255)    # white
FG         = (10, 10, 10)       # near-black
GRAY       = (120, 120, 120)
BORDER     = (0, 60, 120)       # dark-blue for hospital header


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_DIR / name), size)


def draw_prescription(
    filename: str,
    hospital_name: str,
    hospital_address: str,
    hospital_phone: str,
    patient_name: str,
    patient_age: str,
    rx_date: str,
    medications: list[dict],   # keys: name, dosage, unit, frequency, duration
    prescriber: str,
    prescriber_qual: str = "",
    prescriber_reg: str = "",
    specialty: str = "",
) -> Path:
    img = Image.new("RGB", (W, H), BG)
    d   = ImageDraw.Draw(img)

    # ── Fonts ─────────────────────────────────────────────────────────────
    f_hosp      = font("calibrib.ttf", 26)
    f_addr      = font("calibri.ttf",  16)
    f_label     = font("calibrib.ttf", 17)
    f_value     = font("calibri.ttf",  17)
    f_rx        = font("timesbd.ttf",  40)
    f_med_name  = font("calibrib.ttf", 18)
    f_med_sig   = font("calibri.ttf",  16)
    f_dr        = font("calibrib.ttf", 18)
    f_qual      = font("calibrii.ttf", 15)
    f_small     = font("calibri.ttf",  14)
    f_spec      = font("calibrii.ttf", 14)

    # ── Header ────────────────────────────────────────────────────────────
    d.rectangle([(0, 0), (W, 90)], fill=BORDER)
    d.text((W // 2, 14), hospital_name,    font=f_hosp, fill=BG, anchor="mt")
    d.text((W // 2, 48), hospital_address, font=f_addr, fill=(200, 220, 255), anchor="mt")
    d.text((W // 2, 68), hospital_phone,   font=f_addr, fill=(200, 220, 255), anchor="mt")

    if specialty:
        d.rectangle([(0, 90), (W, 112)], fill=(0, 40, 90))
        d.text((W // 2, 101), specialty, font=f_spec, fill=(180, 210, 255), anchor="mm")

    # ── Separator ─────────────────────────────────────────────────────────
    sep_y = 120 if specialty else 98
    d.line([(40, sep_y), (W - 40, sep_y)], fill=BORDER, width=2)

    # ── Patient info row ──────────────────────────────────────────────────
    y = sep_y + 14
    d.text((45, y),   "Name :",  font=f_label, fill=FG)
    d.text((130, y),  patient_name, font=f_value, fill=FG)
    d.text((600, y),  "Age :",   font=f_label, fill=FG)
    d.text((650, y),  f"{patient_age} yrs", font=f_value, fill=FG)

    y += 32
    d.text((45, y),   "Date :",  font=f_label, fill=FG)
    d.text((130, y),  rx_date,   font=f_value, fill=FG)

    # ── Rx symbol ─────────────────────────────────────────────────────────
    y += 48
    d.line([(40, y), (W - 40, y)], fill=GRAY, width=1)
    y += 10
    d.text((45, y), "Rx", font=f_rx, fill=FG)
    y += 55

    # ── Medications ───────────────────────────────────────────────────────
    for i, med in enumerate(medications, 1):
        d.text((50,       y), f"({i})",              font=f_med_name, fill=FG)
        d.text((85,       y), f"Tab. {med['name']}", font=f_med_name, fill=FG)
        qty = f"{med['dosage']} {med.get('unit', 'mg')}"
        d.text((W - 80,   y), qty, font=f_med_name, fill=FG, anchor="rt")
        y += 26
        sig_parts = []
        if med.get("frequency"):
            sig_parts.append(med["frequency"])
        if med.get("duration"):
            sig_parts.append(f"x {med['duration']}")
        if sig_parts:
            d.text((105, y), "  ".join(sig_parts), font=f_med_sig, fill=GRAY)
        y += 36

    # ── Bottom separator ──────────────────────────────────────────────────
    y += 10
    d.line([(40, y), (W - 40, y)], fill=GRAY, width=1)
    y += 20

    # ── Prescriber ────────────────────────────────────────────────────────
    d.text((W - 60, y),     prescriber,      font=f_dr,   fill=FG, anchor="rt")
    if prescriber_qual:
        y += 24
        d.text((W - 60, y), prescriber_qual, font=f_qual, fill=GRAY, anchor="rt")
    if prescriber_reg:
        y += 22
        d.text((W - 60, y), f"Reg. No. {prescriber_reg}", font=f_small, fill=GRAY, anchor="rt")

    # ── Footer ────────────────────────────────────────────────────────────
    d.line([(0, H - 40), (W, H - 40)], fill=BORDER, width=3)
    d.rectangle([(0, H - 40), (W, H)], fill=BORDER)
    d.text((W // 2, H - 22), "For Emergency Contact Hospital Reception",
           font=f_small, fill=(200, 220, 255), anchor="mm")

    out = OUT_DIR / filename
    img.save(out, dpi=(150, 150))
    print(f"  Saved {out}")
    return out


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # ── Batch 1 (p10–p13): General Medicine / Cardiology ──────────────────
    draw_prescription(
        filename="sample_prescription_10.png",
        hospital_name="Apollo Hospitals",
        hospital_address="154/11, Bannerghatta Road, Bangalore - 560 076",
        hospital_phone="Ph.: 080-26304050  |  www.apollohospitals.com",
        patient_name="Mr. Arjun Mehta",
        patient_age="38",
        rx_date="15/06/2024",
        medications=[
            {"name": "Amlodipine",  "dosage": "5",   "unit": "mg", "frequency": "OD", "duration": "30 days"},
            {"name": "Metformin",   "dosage": "500",  "unit": "mg", "frequency": "BD (after food)", "duration": "30 days"},
            {"name": "Aspirin",     "dosage": "75",   "unit": "mg", "frequency": "OD (at night)", "duration": "30 days"},
        ],
        prescriber="Dr. P. Sharma",
        prescriber_qual="MBBS, MD (General Medicine)",
        prescriber_reg="45231",
    )

    draw_prescription(
        filename="sample_prescription_11.png",
        hospital_name="Narayana Health",
        hospital_address="258/A, Bommasandra, Hosur Road, Bangalore - 560 099",
        hospital_phone="Ph.: 080-71222222  |  www.narayanahealth.org",
        patient_name="Mrs. Lakshmi Devi",
        patient_age="62",
        rx_date="20/06/2024",
        medications=[
            {"name": "Atorvastatin", "dosage": "20",  "unit": "mg",  "frequency": "OD (at night)",    "duration": "30 days"},
            {"name": "Losartan",     "dosage": "50",  "unit": "mg",  "frequency": "OD",               "duration": "30 days"},
            {"name": "Omeprazole",   "dosage": "20",  "unit": "mg",  "frequency": "OD (before food)", "duration": "14 days"},
            {"name": "Aspirin",      "dosage": "75",  "unit": "mg",  "frequency": "OD",               "duration": "30 days"},
        ],
        prescriber="Dr. S. Kumar",
        prescriber_qual="MBBS, MD (Cardiology)",
        prescriber_reg="78123",
    )

    draw_prescription(
        filename="sample_prescription_12.png",
        hospital_name="Cloudnine Hospital",
        hospital_address="# 1533, 9th Main, 3rd Block, Jayanagar, Bangalore - 560 011",
        hospital_phone="Ph.: 080-40680000  |  www.cloudninecare.com",
        patient_name="Ms. Priya Nair",
        patient_age="29",
        rx_date="10/06/2024",
        medications=[
            {"name": "Folic Acid",      "dosage": "5",     "unit": "mg",  "frequency": "OD",              "duration": "90 days"},
            {"name": "Vitamin D3",      "dosage": "60000", "unit": "IU",  "frequency": "Once a week",     "duration": "8 weeks"},
            {"name": "Ferrous Sulfate", "dosage": "200",   "unit": "mg",  "frequency": "BD (after food)", "duration": "30 days"},
        ],
        prescriber="Dr. R. Gupta",
        prescriber_qual="MBBS, MS (Obstetrics & Gynaecology)",
        prescriber_reg="33910",
    )

    draw_prescription(
        filename="sample_prescription_13.png",
        hospital_name="Columbia Asia Hospital",
        hospital_address="Kirloskar Business Park, Hebbal, Bangalore - 560 024",
        hospital_phone="Ph.: 080-61653777  |  www.columbiaasia.com",
        patient_name="Mr. Suresh Babu",
        patient_age="55",
        rx_date="12/06/2024",
        medications=[
            {"name": "Telmisartan",  "dosage": "40",   "unit": "mg", "frequency": "OD",               "duration": "30 days"},
            {"name": "Glimepiride",  "dosage": "2",    "unit": "mg", "frequency": "OD (before breakfast)", "duration": "30 days"},
            {"name": "Metformin",    "dosage": "1000", "unit": "mg", "frequency": "BD (after food)",   "duration": "30 days"},
            {"name": "Atorvastatin", "dosage": "10",   "unit": "mg", "frequency": "OD (at night)",    "duration": "30 days"},
            {"name": "Pantoprazole", "dosage": "40",   "unit": "mg", "frequency": "OD (before food)", "duration": "14 days"},
        ],
        prescriber="Dr. A. Krishnamurthy",
        prescriber_qual="MBBS, MD (General Medicine)",
        prescriber_reg="56789",
    )

    # ── Batch 2 (p14–p21): New diverse specialties ─────────────────────────

    draw_prescription(
        filename="sample_prescription_14.png",
        hospital_name="Fortis Hospital",
        hospital_address="14, Cunningham Road, Bangalore - 560 052",
        hospital_phone="Ph.: 080-66214444  |  www.fortishealthcare.com",
        patient_name="Mr. Vikram Singh",
        patient_age="45",
        rx_date="03/07/2024",
        specialty="Department of Neurology",
        medications=[
            {"name": "Levetiracetam",  "dosage": "500",  "unit": "mg", "frequency": "BD",               "duration": "90 days"},
            {"name": "Clobazam",       "dosage": "10",   "unit": "mg", "frequency": "OD (at night)",    "duration": "30 days"},
            {"name": "Vitamin B12",    "dosage": "1500", "unit": "mcg","frequency": "OD",               "duration": "30 days"},
        ],
        prescriber="Dr. M. Reddy",
        prescriber_qual="MBBS, DM (Neurology)",
        prescriber_reg="61200",
    )

    draw_prescription(
        filename="sample_prescription_15.png",
        hospital_name="Manipal Hospital",
        hospital_address="98, HAL Airport Road, Bangalore - 560 017",
        hospital_phone="Ph.: 080-25024444  |  www.manipalhospitals.com",
        patient_name="Mrs. Anita Desai",
        patient_age="34",
        rx_date="08/07/2024",
        specialty="Department of Dermatology",
        medications=[
            {"name": "Doxycycline",    "dosage": "100",  "unit": "mg", "frequency": "OD (after food)",  "duration": "21 days"},
            {"name": "Adapalene",      "dosage": "0.1",  "unit": "%",  "frequency": "Apply at night",   "duration": "8 weeks"},
            {"name": "Cetirizine",     "dosage": "10",   "unit": "mg", "frequency": "OD (at night)",    "duration": "14 days"},
            {"name": "Sunscreen SPF50","dosage": "1",    "unit": "application", "frequency": "BD",      "duration": "Ongoing"},
        ],
        prescriber="Dr. K. Iyer",
        prescriber_qual="MBBS, MD (Dermatology)",
        prescriber_reg="29874",
    )

    draw_prescription(
        filename="sample_prescription_16.png",
        hospital_name="BGS Gleneagles Hospital",
        hospital_address="Uttarahalli, Kengeri, Bangalore - 560 060",
        hospital_phone="Ph.: 080-26424444  |  www.bgsgleneagles.com",
        patient_name="Mr. Rajan Pillai",
        patient_age="58",
        rx_date="11/07/2024",
        specialty="Department of Orthopaedics",
        medications=[
            {"name": "Etoricoxib",     "dosage": "90",  "unit": "mg", "frequency": "OD (after food)",  "duration": "7 days"},
            {"name": "Pantoprazole",   "dosage": "40",  "unit": "mg", "frequency": "OD (before food)", "duration": "7 days"},
            {"name": "Calcium",        "dosage": "500", "unit": "mg", "frequency": "BD (after food)",  "duration": "60 days"},
            {"name": "Vitamin D3",     "dosage": "60000","unit": "IU","frequency": "Once a week",      "duration": "8 weeks"},
            {"name": "Methycobalamin", "dosage": "500", "unit": "mcg","frequency": "BD",               "duration": "30 days"},
        ],
        prescriber="Dr. J. Thomas",
        prescriber_qual="MBBS, MS (Orthopaedics)",
        prescriber_reg="44512",
    )

    draw_prescription(
        filename="sample_prescription_17.png",
        hospital_name="Sakra World Hospital",
        hospital_address="52/2, Devarabeesanahalli, Outer Ring Road, Bangalore - 560 103",
        hospital_phone="Ph.: 080-49694969  |  www.sakraworldhospital.com",
        patient_name="Ms. Deepa Menon",
        patient_age="27",
        rx_date="15/07/2024",
        specialty="Department of Psychiatry",
        medications=[
            {"name": "Escitalopram",   "dosage": "10",  "unit": "mg", "frequency": "OD (morning)",     "duration": "30 days"},
            {"name": "Clonazepam",     "dosage": "0.5", "unit": "mg", "frequency": "OD (at night)",    "duration": "14 days"},
            {"name": "Melatonin",      "dosage": "3",   "unit": "mg", "frequency": "OD (30 min before bed)", "duration": "30 days"},
        ],
        prescriber="Dr. S. Rao",
        prescriber_qual="MBBS, MD (Psychiatry)",
        prescriber_reg="38876",
    )

    draw_prescription(
        filename="sample_prescription_18.png",
        hospital_name="Aster CMI Hospital",
        hospital_address="43/2, New Airport Road, NH-7, Bangalore - 560 092",
        hospital_phone="Ph.: 080-43422222  |  www.astercmi.in",
        patient_name="Mr. Harish Gowda",
        patient_age="50",
        rx_date="18/07/2024",
        specialty="Department of Pulmonology",
        medications=[
            {"name": "Montelukast",    "dosage": "10",  "unit": "mg", "frequency": "OD (at night)",    "duration": "30 days"},
            {"name": "Budesonide",     "dosage": "200", "unit": "mcg","frequency": "BD (inhaler)",      "duration": "30 days"},
            {"name": "Salbutamol",     "dosage": "100", "unit": "mcg","frequency": "SOS (inhaler)",     "duration": "As needed"},
            {"name": "Levocetirizine", "dosage": "5",   "unit": "mg", "frequency": "OD (at night)",    "duration": "14 days"},
        ],
        prescriber="Dr. P. Nair",
        prescriber_qual="MBBS, MD (Pulmonology)",
        prescriber_reg="52340",
    )

    draw_prescription(
        filename="sample_prescription_19.png",
        hospital_name="St. Johns Medical College Hospital",
        hospital_address="Sarjapur Road, Koramangala, Bangalore - 560 034",
        hospital_phone="Ph.: 080-22065000  |  www.stjohns.in",
        patient_name="Mrs. Kavitha Rao",
        patient_age="41",
        rx_date="22/07/2024",
        specialty="Department of Endocrinology",
        medications=[
            {"name": "Levothyroxine",  "dosage": "50",  "unit": "mcg","frequency": "OD (empty stomach)","duration": "90 days"},
            {"name": "Metformin",      "dosage": "500", "unit": "mg", "frequency": "BD (after food)",   "duration": "30 days"},
            {"name": "Vitamin B12",    "dosage": "1500","unit": "mcg","frequency": "OD",                "duration": "30 days"},
            {"name": "Calcium",        "dosage": "1000","unit": "mg", "frequency": "OD (after food)",   "duration": "60 days"},
        ],
        prescriber="Dr. N. Sharma",
        prescriber_qual="MBBS, DM (Endocrinology)",
        prescriber_reg="71089",
    )

    draw_prescription(
        filename="sample_prescription_20.png",
        hospital_name="M.S. Ramaiah Medical College Hospital",
        hospital_address="New BEL Road, MSRIT Post, Bangalore - 560 054",
        hospital_phone="Ph.: 080-23600822  |  www.msrmc.ac.in",
        patient_name="Mr. Abdul Rehman",
        patient_age="66",
        rx_date="25/07/2024",
        specialty="Department of Nephrology",
        medications=[
            {"name": "Amlodipine",     "dosage": "5",   "unit": "mg", "frequency": "OD",               "duration": "30 days"},
            {"name": "Furosemide",     "dosage": "40",  "unit": "mg", "frequency": "OD (morning)",     "duration": "30 days"},
            {"name": "Sodium Bicarb",  "dosage": "500", "unit": "mg", "frequency": "TDS (after food)", "duration": "30 days"},
            {"name": "Calcium Acetate","dosage": "667", "unit": "mg", "frequency": "TDS (with meals)", "duration": "30 days"},
            {"name": "Erythropoietin", "dosage": "4000","unit": "IU", "frequency": "Twice a week",     "duration": "4 weeks"},
        ],
        prescriber="Dr. V. Krishnan",
        prescriber_qual="MBBS, DM (Nephrology)",
        prescriber_reg="83421",
    )

    draw_prescription(
        filename="sample_prescription_21.png",
        hospital_name="Jayadeva Institute of Cardiovascular Sciences",
        hospital_address="Bannerghatta Road, Jayanagar, Bangalore - 560 069",
        hospital_phone="Ph.: 080-26573135  |  www.jayadevacardiology.com",
        patient_name="Mr. Gopal Krishnaswamy",
        patient_age="72",
        rx_date="28/07/2024",
        specialty="Department of Cardiology",
        medications=[
            {"name": "Ramipril",       "dosage": "5",   "unit": "mg", "frequency": "OD",               "duration": "30 days"},
            {"name": "Carvedilol",     "dosage": "6.25","unit": "mg", "frequency": "BD (after food)",  "duration": "30 days"},
            {"name": "Spironolactone", "dosage": "25",  "unit": "mg", "frequency": "OD",               "duration": "30 days"},
            {"name": "Furosemide",     "dosage": "40",  "unit": "mg", "frequency": "OD (morning)",     "duration": "30 days"},
            {"name": "Clopidogrel",    "dosage": "75",  "unit": "mg", "frequency": "OD",               "duration": "30 days"},
            {"name": "Atorvastatin",   "dosage": "40",  "unit": "mg", "frequency": "OD (at night)",    "duration": "30 days"},
        ],
        prescriber="Dr. B. Venkatesh",
        prescriber_qual="MBBS, DM (Cardiology)",
        prescriber_reg="90123",
    )

    print("\nDone — 12 prescription images generated (p10-p21).")


if __name__ == "__main__":
    main()
