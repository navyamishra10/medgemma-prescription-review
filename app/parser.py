from __future__ import annotations
import json
import re
from dataclasses import dataclass
from typing import Optional

from pydantic import ValidationError

from app.schema import PrescriptionExtraction


@dataclass
class ParseResult:
    """Result of attempting to parse a model's raw text output into a structured extraction."""

    extraction: PrescriptionExtraction
    success: bool
    error: Optional[str] = None


def parse_extraction_response(raw_text: str) -> ParseResult:
    """
    Parse raw model output into a validated PrescriptionExtraction.
    Never raises — returns success=False + error string on any failure.
    """
    try:
        raw_json = _extract_json(raw_text)
    except ValueError as e:
        return _failure(str(e))

    try:
        data = json.loads(raw_json)
    except json.JSONDecodeError as e:
        return _failure(f"JSON decode error: {e}")

    data = _normalize(data)

    try:
        extraction = PrescriptionExtraction.model_validate(data)
    except ValidationError as e:
        return _failure(f"Schema validation error: {e}")

    return ParseResult(extraction=extraction, success=True)


# ------------------------------------------------------------------
# Internal helpers
# ------------------------------------------------------------------

def _extract_json(text: str) -> str:
    # 1. Try ```json ... ``` fence
    fence = re.search(r"```json\s*([\s\S]*?)```", text)
    if fence:
        return fence.group(1).strip()

    # 2. Try ``` ... ``` fence (no language tag)
    fence = re.search(r"```\s*([\s\S]*?)```", text)
    if fence:
        candidate = fence.group(1).strip()
        if candidate.startswith("{"):
            return candidate

    # 3. Try bare JSON — find outermost { ... }
    start = text.find("{")
    if start != -1:
        depth = 0
        for i, ch in enumerate(text[start:], start):
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return text[start : i + 1]

    raise ValueError("No JSON object found in model output")


def _normalize(data: dict) -> dict:
    """
    Handle the case where a model returns medications as a dict
    keyed by index instead of a list.
    e.g. {"medications": {"0": {...}, "1": {...}}}
    """
    meds = data.get("medications")
    if isinstance(meds, dict):
        data["medications"] = list(meds.values())
    return data


def _failure(error: str) -> ParseResult:
    return ParseResult(
        extraction=PrescriptionExtraction(),
        success=False,
        error=error,
    )
