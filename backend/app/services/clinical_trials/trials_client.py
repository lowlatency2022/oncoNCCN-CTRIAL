"""Queries the public ClinicalTrials.gov API v2 (no key/auth required) and
matches results to a patient profile via a simple filtered search -- keyword
terms from the profile plus a recruiting-status filter, no custom scoring.
"""
import logging

import httpx

from app.core.cancer_types import CANCER_TYPES
from app.core.config import get_settings
from app.models.patient_profile import PatientProfile
from app.models.trials import TrialLocation, TrialMatch, TrialSearchResponse
from app.services.clinical_trials.geocoding import geocode_location
from app.services.clinical_trials.trial_scoring import score_trials

logger = logging.getLogger(__name__)

_FIELDS = [
    "NCTId",
    "BriefTitle",
    "OverallStatus",
    "Condition",
    "BriefSummary",
    "EligibilityCriteria",
    "LocationFacility",
    "LocationCity",
    "LocationState",
    "LocationCountry",
    "LocationGeoPoint",
]

_RECRUITING_STATUSES = "RECRUITING,NOT_YET_RECRUITING"


def _build_term(profile: PatientProfile) -> str:
    parts: list[str] = []
    if profile.diagnosis.stage_group:
        parts.append(f"Stage {profile.diagnosis.stage_group}")
    if profile.diagnosis.disease_setting:
        parts.append(profile.diagnosis.disease_setting.replace("_", " "))
    for biomarker in profile.biomarkers:
        if biomarker.status != "unknown":
            parts.append(f"{biomarker.name} {biomarker.status}")
    return " ".join(parts)


def search_trials(profile: PatientProfile, radius_miles: int | None = None) -> TrialSearchResponse:
    settings = get_settings()
    radius = radius_miles or settings.trials_default_radius_miles

    params: dict[str, str] = {
        "query.cond": CANCER_TYPES[profile.diagnosis.cancer_type].display_name,
        "filter.overallStatus": _RECRUITING_STATUSES,
        "fields": ",".join(_FIELDS),
        "pageSize": str(settings.trials_candidate_pool_size),
    }
    term = _build_term(profile)
    if term:
        params["query.term"] = term

    location_resolved = False
    if profile.demographics.location:
        coords = geocode_location(profile.demographics.location)
        if coords:
            lat, lon = coords
            params["filter.geo"] = f"distance({lat},{lon},{radius}mi)"
            location_resolved = True

    response = httpx.get(settings.ct_gov_base_url, params=params, timeout=10.0)
    response.raise_for_status()
    payload = response.json()

    trials = [_parse_study(study) for study in payload.get("studies", [])]
    trials = score_trials(profile, trials)[: settings.trials_page_size]

    return TrialSearchResponse(
        trials=trials,
        query_used=" | ".join(f"{k}={v}" for k, v in params.items()),
        total_count=len(trials),
        location_resolved=location_resolved,
    )


def _parse_study(study: dict) -> TrialMatch:
    protocol = study.get("protocolSection", {})
    identification = protocol.get("identificationModule", {})
    status_module = protocol.get("statusModule", {})
    description = protocol.get("descriptionModule", {})
    eligibility = protocol.get("eligibilityModule", {})
    contacts = protocol.get("contactsLocationsModule", {})

    nct_id = identification.get("nctId", "")
    locations = [
        TrialLocation(
            facility=loc.get("facility"),
            city=loc.get("city"),
            state=loc.get("state"),
            country=loc.get("country"),
        )
        for loc in contacts.get("locations", [])
    ]

    return TrialMatch(
        nct_id=nct_id,
        title=identification.get("briefTitle", ""),
        status=status_module.get("overallStatus", ""),
        brief_summary=description.get("briefSummary"),
        eligibility_criteria=eligibility.get("eligibilityCriteria"),
        url=f"https://clinicaltrials.gov/study/{nct_id}",
        locations=locations,
    )
