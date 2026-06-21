from __future__ import annotations
from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field
import uuid

class ReviewStatus(str, Enum):
    pending = "pending"
    approved = "approved"
    edited = "edited"
    rejected = "rejected"


class RuntimeMode(str, Enum):
    mock = "mock"
    local = "local"
    hosted = "hosted"


class MedicationItem(BaseModel):
    medication_name: Optional[str] = None
    dosage: Optional[str] = None
    unit: Optional[str] = None
    frequency: Optional[str] = None
    route: Optional[str] = None
    duration: Optional[str] = None
    special_instructions: Optional[str] = None
    uncertainty_notes: Optional[str] = None


class PrescriptionExtraction(BaseModel):
    hospital_name: Optional[str] = None
    hospital_address: Optional[str] = None
    patient_name: Optional[str] = None
    patient_age: Optional[str] = None
    prescriber_name: Optional[str] = None
    prescription_date: Optional[str] = None
    medications: list[MedicationItem] = Field(default_factory=list)


class ReviewInfo(BaseModel):
    status: ReviewStatus = ReviewStatus.pending
    reviewer_notes: Optional[str] = None
    reviewed_at: Optional[datetime] = None


class RunMetadata(BaseModel):
    model_name: str = "medgemma"
    model_version: Optional[str] = None
    runtime: RuntimeMode = RuntimeMode.mock
    latency_ms: Optional[float] = None
    prompt_template: Optional[str] = None
    hardware_info: Optional[dict] = None
    parse_success: Optional[bool] = None


class PrescriptionRecord(BaseModel):
    record_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    source_file: str
    method: str = "medgemma"
    extracted: PrescriptionExtraction = Field(default_factory=PrescriptionExtraction)
    review: ReviewInfo = Field(default_factory=ReviewInfo)
    run_metadata: RunMetadata = Field(default_factory=RunMetadata)

