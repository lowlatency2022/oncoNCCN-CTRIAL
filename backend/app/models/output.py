"""Output-side models: citations, retrieved chunks, and the two response
shapes (clinician card / patient explanation)."""
from typing import Literal, Optional

from pydantic import BaseModel, Field

from app.models.patient_profile import PatientProfile

# Fixed clinician-card section order (REQ-F-10). The key is also the
# `section_type` metadata value chunks are tagged and filtered on.
CLINICIAN_CARD_SECTIONS: list[tuple[str, str]] = [
    ("category_1_preferred", "Preferred Treatment Approaches (Strong Evidence)"),
    ("category_2a_alternatives", "Additional Treatment Options / Considerations"),
    ("radiation", "Radiation"),
    ("surgical_recommendation", "Surgical Recommendation"),
    ("biomarker_guided_therapy", "Biomarker-Guided Therapy"),
    ("follow_up_surveillance", "Follow-up & Surveillance"),
    ("clinical_pearls", "Clinical Pearls"),
]

NOT_SPECIFIED_TEXT = "Not specified in retrieved guideline context"


class Citation(BaseModel):
    guideline_name: str
    guideline_version: str
    section: str
    section_type: str


class RetrievedChunk(BaseModel):
    chunk_id: str
    text: str
    citation: Citation
    score: Optional[float] = None


class CardSection(BaseModel):
    key: str
    title: str
    content: str
    citations: list[Citation] = Field(default_factory=list)
    grounded: bool  # False when it fell back to NOT_SPECIFIED_TEXT (REQ-F-13)


class GroundingMeta(BaseModel):
    total_chunks_used: int
    guideline_version: str
    audit_id: str


class ClinicianCardResponse(BaseModel):
    mode: Literal["clinician"] = "clinician"
    profile: PatientProfile
    sections: list[CardSection]
    grounding: GroundingMeta
    guardrail_flags: list[str] = Field(default_factory=list)


class TreatmentApproach(BaseModel):
    summary: str
    citations: list[Citation] = Field(default_factory=list)


class PatientExplanationResponse(BaseModel):
    mode: Literal["patient"] = "patient"
    profile: PatientProfile
    diagnosis_explanation: str
    biomarker_explanation: str
    treatment_approaches: list[TreatmentApproach]
    questions_for_care_team: list[str]
    disclaimer: str
    data_completeness_note: Optional[str] = None
    grounding: GroundingMeta
    guardrail_flags: list[str] = Field(default_factory=list)
