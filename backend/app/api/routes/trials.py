"""POST /api/trials/search -- matches the patient profile against live
ClinicalTrials.gov trials. Uses the same tolerant profile-building path as
patient mode (REQ-F-4): trial search should still work on partial data.
"""
import httpx
from fastapi import APIRouter, HTTPException

from app.models.patient_profile import RawFormInput
from app.models.trials import TrialSearchResponse
from app.services.clinical_trials.trials_client import search_trials
from app.services.profile_builder import build_profile
from app.utils.errors import ProfileValidationError

router = APIRouter()


@router.post("/trials/search", response_model=TrialSearchResponse)
def trials_search(raw: RawFormInput) -> TrialSearchResponse:
    try:
        profile = build_profile(raw, strict=False)
    except ProfileValidationError as exc:
        raise HTTPException(status_code=422, detail={"missing_fields": exc.missing_fields}) from exc
    try:
        return search_trials(profile, radius_miles=raw.radius_miles)
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail="Could not reach ClinicalTrials.gov") from exc
