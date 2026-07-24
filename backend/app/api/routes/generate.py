"""POST /api/generate/clinician and /api/generate/patient.

Both share one request shape (`RawFormInput`) and one profile builder;
only the `strict` flag and which generation service runs afterward differ
-- this is the shared-profile seam from spec SS8 showing up at the API layer.
"""
from fastapi import APIRouter, HTTPException

from app.models.output import ClinicianCardResponse, PatientExplanationResponse
from app.models.patient_profile import RawFormInput
from app.services.generation.clinician_mode import generate_clinician_card
from app.services.generation.patient_mode import generate_patient_explanation
from app.services.profile_builder import build_profile
from app.utils.errors import ProfileValidationError

router = APIRouter()


@router.post("/generate/clinician", response_model=ClinicianCardResponse)
def generate_clinician(raw: RawFormInput) -> ClinicianCardResponse:
    try:
        profile = build_profile(raw, strict=True)
    except ProfileValidationError as exc:
        raise HTTPException(status_code=422, detail={"missing_fields": exc.missing_fields}) from exc

    return generate_clinician_card(profile)


@router.post("/generate/patient", response_model=PatientExplanationResponse)
def generate_patient(raw: RawFormInput) -> PatientExplanationResponse:
    # REQ-F-4: patient mode tolerates missing clinical fields, but cancer_type
    # is structurally required (retrieval/vocab can't run without it), so
    # build_profile can still raise here even with strict=False.
    try:
        profile = build_profile(raw, strict=False)
    except ProfileValidationError as exc:
        raise HTTPException(status_code=422, detail={"missing_fields": exc.missing_fields}) from exc

    return generate_patient_explanation(profile)
