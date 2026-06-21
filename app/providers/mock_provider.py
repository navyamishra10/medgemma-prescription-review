from __future__ import annotations
import json
import re
import time
from typing import Optional
from PIL import Image

from .base import MedGemmaProvider, MedGemmaResponse
from app.prompts import NO_TEXT_PLACEHOLDER
from app.schema import RuntimeMode


class MockMedGemmaProvider(MedGemmaProvider):
    runtime = RuntimeMode.mock

    def __init__(self, model_version: str = "mock-1.0"):
        self.model_version = model_version

    def run(self, prompt: str, image: Optional[Image.Image] = None) -> MedGemmaResponse:
        start = time.perf_counter()

        source_text = self._extract_source_text(prompt)
        is_image_only = (not source_text) or (NO_TEXT_PLACEHOLDER in source_text)

        extraction = self._image_only_extraction() if is_image_only else self._parse_text(source_text)
        raw_json = json.dumps(extraction, indent=2)

        if is_image_only:
            raw_text = (
                "Analyzing the prescription image...\n\n"
                f"```json\n{raw_json}\n```\n\n"
                "Note: Extracted from image input. Human review required."
            )
        else:
            raw_text = f"```json\n{raw_json}\n```"

        latency_ms = (time.perf_counter() - start) * 1000
        return MedGemmaResponse(
            raw_text=raw_text,
            latency_ms=latency_ms,
            model_name="medgemma",
            model_version=self.model_version,
        )

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _extract_source_text(self, prompt: str) -> str:
        # Match exactly "---" on its own line (not part of a longer dash line like "------...")
        m = re.search(r"(?m)^---$(.*?)^---$", prompt, re.DOTALL)
        return m.group(1).strip() if m else ""

    def _image_only_extraction(self) -> dict:
        return {
            "hospital_name": None,
            "hospital_address": None,
            "patient_name": None,
            "patient_age": None,
            "prescriber_name": None,
            "prescription_date": None,
            "medications": [
                {
                    "medication_name": None,
                    "dosage": None,
                    "unit": None,
                    "frequency": None,
                    "route": None,
                    "duration": None,
                    "special_instructions": None,
                    "uncertainty_notes": "Image-only input; manual review required",
                }
            ],
        }

    def _parse_text(self, text: str) -> dict:
        return {
            "hospital_name": self._hospital_name(text),
            "hospital_address": self._hospital_address(text),
            "patient_name": self._patient_name(text),
            "patient_age": self._patient_age(text),
            "prescriber_name": self._prescriber_name(text),
            "prescription_date": self._prescription_date(text),
            "medications": self._medications(text),
        }

    def _find(self, text: str, patterns: list[str], flags: int = 0) -> Optional[str]:
        for pat in patterns:
            m = re.search(pat, text, flags)
            if m:
                return m.group(1).strip()
        return None

    def _hospital_name(self, text: str) -> Optional[str]:
        raw = self._find(text, [
            r"^([A-Za-z][^\n]{2,60}(?:Hospital|HOSPITAL|Clinic|CLINIC|Practice|Medical|MEDICAL|Health|Centre|Center)[^\n]*)",
        ], flags=re.MULTILINE)
        if raw:
            # Strip trailing OCR noise after the keyword (e.g. "CITY CARE HOSPITAL ne CITY CARE")
            raw = re.split(r"\s{2,}|\s+(?:ne|me|be|de)\s", raw)[0].strip()
        return raw or None

    def _hospital_address(self, text: str) -> Optional[str]:
        return self._find(text, [
            r"(\d+\s+\w[\w\s]+(?:Street|St|Avenue|Ave|Road|Rd|Drive|Dr|Boulevard|Blvd|Lane|Ln|Way|Suite)[^\n]*)",
        ])

    def _patient_name(self, text: str) -> Optional[str]:
        raw = self._find(text, [
            r"Patient\s*[:\-]\s*([A-Za-z][A-Za-z\s\.]+)",
            r"Pt\s*[.:\-]\s*([A-Za-z][A-Za-z\s\.]+)",
            # OCR sometimes inserts "= " between the colon and the name/title
            r"Name\s*[:\-]\s*(?:=\s*)?(?:Mr\.?|Mrs\.?|Ms\.?|Mx\.?)?\s*([A-Za-z][A-Za-z\s\.]+)",
            r"Name\s*[:\-]\s*(?:=\s*)?([A-Za-z][A-Za-z\s\.]+)",
        ])
        if raw:
            # strip trailing label words that got caught (Age, DOB, Date, Dr)
            raw = re.split(r"\s{2,}|DOB|Date|Dr|Age", raw)[0]
        return raw.strip() if raw else None

    def _patient_age(self, text: str) -> Optional[str]:
        # "Age: 52 yrs" / "Age : 52" — require ≥2 digits to avoid OCR noise like "4S"
        m = re.search(r"(?i)\bage\s*[:\-]?\s*(\d{2,3})\s*(?:yrs?|years?)?", text)
        if m and 0 < int(m.group(1)) <= 130:
            return m.group(1)
        # "60/M" or "60/F" — age/gender shorthand common in Indian prescriptions
        m = re.search(r"\b(\d{2,3})\s*/\s*[MFmf]\b", text)
        if m and 0 < int(m.group(1)) <= 130:
            return m.group(1)
        # DOB → derive age  e.g. "DOB: 11/02/1980" or "DOB: 1980-02-11"
        dob = self._find(text, [
            r"(?i)dob\s*[:\-]\s*(\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4})",
            r"(?i)(?:date\s+of\s+birth|birth\s+date)\s*[:\-]\s*(\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4})",
            r"(?i)dob\s*[:\-]\s*(\d{4}[\/\-]\d{1,2}[\/\-]\d{1,2})",
        ])
        if dob:
            try:
                from datetime import date
                parts = re.split(r"[\/\-]", dob)
                if len(parts) == 3:
                    nums = [int(p) for p in parts]
                    # Determine which part is the year
                    if nums[0] > 31:          # YYYY-MM-DD
                        birth = date(nums[0], nums[1], nums[2])
                    elif nums[2] > 31:        # DD/MM/YYYY or MM/DD/YYYY
                        birth = date(nums[2] if nums[2] > 99 else 2000 + nums[2],
                                     nums[1], nums[0])
                    else:
                        birth = None
                    if birth:
                        today = date.today()
                        age = today.year - birth.year - (
                            (today.month, today.day) < (birth.month, birth.day)
                        )
                        if 0 < age <= 130:
                            return str(age)
            except (ValueError, TypeError):
                pass
        return None

    def _prescriber_name(self, text: str) -> Optional[str]:
        raw = self._find(text, [
            r"Prescriber\s*[:\-]\s*(.+)",
            r"^Dr\s*[:\-]\s*(.+)",
        ], flags=re.MULTILINE)
        if raw:
            raw = re.split(r"\s{2,}|NPI|Nel|Lic|Reg\b", raw)[0]
            return raw.strip()
        # Match "Dr." including common OCR misreads: De., Dn., Di., Dv., dy., dr.
        # [a-z.]* (not +) allows single-letter initials such as "N." in "Dr. N. Prakash".
        # Stop at newline to avoid pulling in credentials from the next line.
        m = re.search(
            r"(?i)d[yrneo]\.?[^\S\n]+([A-Za-z][a-z.]*(?:[^\S\n]+[A-Za-z][a-z.]*)(?:[^\S\n]+(?:MD|M\.D\.|DO|MBBS))?)",
            text,
        )
        if m:
            name = m.group(1).split("\n")[0].strip().rstrip(",")
            return "Dr. " + name.title()
        return None

    def _prescription_date(self, text: str) -> Optional[str]:
        months = {
            "jan": "01", "feb": "02", "mar": "03", "apr": "04",
            "may": "05", "jun": "06", "jul": "07", "aug": "08",
            "sep": "09", "oct": "10", "nov": "11", "dec": "12",
        }

        # Only look on lines labelled as a prescription date (not DOB lines)
        date_lines = [
            line for line in text.splitlines()
            if re.search(r"(?i)(rx\s*date|date|prescription\s*date)\s*[:\-]", line)
            and not re.search(r"(?i)(dob|birth|born)", line)
        ]
        search_text = "\n".join(date_lines) if date_lines else text

        # YYYY-MM-DD
        m = re.search(r"(\d{4}-\d{2}-\d{2})", search_text)
        if m:
            return m.group(1)
        # DD/MM/YYYY or MM/DD/YYYY (4-digit year)
        # If first segment > 12 it cannot be a month, so treat as DD/MM/YYYY.
        m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", search_text)
        if m:
            d1, d2, yr = int(m.group(1)), int(m.group(2)), int(m.group(3))
            if d1 > 12:  # definitely DD/MM/YYYY
                return f"{yr}-{d2:02d}-{d1:02d}"
            return f"{yr}-{d1:02d}-{d2:02d}"
        # DD/MM/YY (2-digit year — common in Indian prescriptions)
        m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{2})\b", search_text)
        if m:
            yy = int(m.group(3))
            year = 2000 + yy if yy < 50 else 1900 + yy
            return f"{year}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
        # DD Mon YYYY
        m = re.search(r"(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})", search_text)
        if m:
            month = months.get(m.group(2)[:3].lower())
            if month:
                return f"{m.group(3)}-{month}-{int(m.group(1)):02d}"
        return None

    def _medications(self, text: str) -> list[dict]:
        # Split on: "1." numbered list  OR  "(1)" / "(2)" parenthesised format
        blocks = re.split(r"\n\s*(?:\(\d+\)|\d+[\.)]\s)", text)
        # Fallback: split on lines starting with a medication form abbreviation
        if len(blocks) <= 1:
            blocks = re.split(
                r"\n(?=\s*(?:[^\n]{0,6}\s)?(?:Tab|Tob|Tah|Cap|Inj|Syr|Oint|Drop)\.?\s+[A-Z])",
                text,
            )
        meds = []
        for block in blocks[1:]:
            lines = [l.strip() for l in block.strip().splitlines() if l.strip()]
            if not lines:
                continue
            first = lines[0]
            rest = "\n".join(lines[1:])

            # Strip leading OCR noise (e.g. "()", "Q", "3 ") then form prefix (Tab., Cap., etc.)
            first = re.sub(r"^[\s\(\)\dQq@\+\-]+", "", first.strip())
            first = re.sub(r"^(?:Tab|Tob|Tah|Cap|Inj|Syr|Oint|Drop)\.?\s+", "", first, flags=re.IGNORECASE)
            dose_m = re.search(r"(\d+(?:\.\d+)?)\s*(mg|mcg|ml|g|units?|IU|tabs?)?", first, re.IGNORECASE)
            if dose_m:
                dosage = dose_m.group(1)
                unit = dose_m.group(2) or None
                med_name = first[: dose_m.start()].strip() or first
            else:
                med_name = first.split("  ")[0].strip()
                # dosage may be on its own labelled line e.g. "Dosage : 500 mg"
                dosage_line = re.search(
                    r"Dosage\s*[:\-]\s*(\d+(?:\.\d+)?)\s*(mg|mcg|ml|g|units?|IU|tabs?)?",
                    rest, re.IGNORECASE,
                )
                dosage = dosage_line.group(1) if dosage_line else None
                unit = dosage_line.group(2) if dosage_line else None

            frequency = self._find(rest, [
                r"Sig\s*[:\-]\s*(.+)",
                r"Frequency\s*[:\-]\s*(.+)",
            ])
            route = self._find(rest, [r"Route\s*[:\-]\s*(.+)"])
            duration = self._find(rest, [
                r"Duration\s*[:\-]\s*(.+)",
                r"x\s*(\d+\s*days?)",
            ])
            special = self._find(rest, [
                r"(?:Instructions?|Note)\s*[:\-]\s*(.+)",
            ])
            uncertainty = None
            if re.search(r"unclear|illegible|low.?conf", rest, re.IGNORECASE):
                uncertainty = "Handwriting unclear in parts — manual review required"

            meds.append({
                "medication_name": med_name or None,
                "dosage": dosage,
                "unit": unit,
                "frequency": frequency,
                "route": route,
                "duration": duration,
                "special_instructions": special,
                "uncertainty_notes": uncertainty,
            })

        if not meds:
            meds.append({
                "medication_name": None,
                "dosage": None,
                "unit": None,
                "frequency": None,
                "route": None,
                "duration": None,
                "special_instructions": None,
                "uncertainty_notes": "Could not parse medications from source text",
            })
        return meds
