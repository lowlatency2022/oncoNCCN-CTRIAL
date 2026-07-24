"""De-identification guard (REQ-DP-1).

`PatientProfile` never carries name/MRN/DOB fields by construction, but the
LLM payload is still built through this whitelist rather than a raw
`.model_dump()` -- so a future field added to the profile for another agent
doesn't silently start flowing into prompts sent to a third-party LLM.
"""
from app.models.patient_profile import PatientProfile


def to_deidentified_summary(profile: PatientProfile) -> dict:
    """Return only the clinical fields relevant to guideline retrieval /
    generation. Explicitly excludes `profile_id` (a correlation handle) and
    demographics.sex is kept only insofar as it can affect guideline
    applicability; age is not a direct identifier at this granularity."""
    return {
        "age": profile.demographics.age,
        "sex": profile.demographics.sex,
        "ecog": profile.performance_status.ecog,
        "cancer_type": profile.diagnosis.cancer_type,
        "histology": profile.diagnosis.histology,
        "stage_group": profile.diagnosis.stage_group,
        "tnm": profile.diagnosis.tnm,
        "disease_setting": profile.diagnosis.disease_setting,
        "biomarkers": [
            {"name": b.name, "status": b.status, "detail": b.detail} for b in profile.biomarkers
        ],
        "line_of_therapy": profile.prior_treatment.line_of_therapy,
        "prior_surgery": profile.prior_treatment.surgery,
        "prior_radiation": profile.prior_treatment.radiation,
        "prior_systemic_therapy": profile.prior_treatment.systemic_therapy,
        "metastatic_sites": profile.clinical_status.metastatic_sites,
        "resectable": profile.clinical_status.resectable,
        "symptoms": profile.clinical_status.symptoms,
        "data_completeness": profile.data_completeness,
    }
