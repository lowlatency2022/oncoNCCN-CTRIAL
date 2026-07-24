"""Patient profile models.

`PatientProfile` is the shared, agent-agnostic contract from spec SS8 -- it
carries only neutral clinical facts, no NCCN-specific or trial-specific
assumptions, so a future Trial Matching agent (SS12) can consume it unchanged.

`RawFormInput` is the looser shape the frontend submits; `profile_builder`
(app/services/profile_builder.py) turns one into the other.
"""
from typing import Literal, Optional

from pydantic import BaseModel, Field

BiomarkerStatus = Literal["positive", "negative", "unknown"]

# Which guideline corpus to draw on in addition to the default global one
# (NCI PDQ + NCCN patient guides). "india" adds the ICMR consensus-document
# content on top of, not instead of, the global corpus -- see
# app/services/retrieval/query_builder.py.
GuidelineRegion = Literal["global", "india"]


class BiomarkerInput(BaseModel):
    name: str
    status: BiomarkerStatus = "unknown"
    detail: Optional[str] = None


class RawFormInput(BaseModel):
    """Shape posted by the frontend form. Everything is optional here --
    REQ-F-3 (clinician-required fields) and REQ-F-4 (patient tolerance) are
    enforced by profile_builder, not by this schema, so both modes share one
    input contract."""

    age: Optional[int] = None
    sex: Optional[str] = None
    location: Optional[str] = None
    radius_miles: Optional[int] = None
    ecog: Optional[int] = None
    region: GuidelineRegion = "global"

    cancer_type: Optional[str] = None
    histology: Optional[str] = None
    stage_group: Optional[str] = None
    disease_setting: Optional[str] = None
    tnm: Optional[str] = None

    line_of_therapy: Optional[str] = None
    biomarkers: list[BiomarkerInput] = Field(default_factory=list)

    metastatic_sites: list[str] = Field(default_factory=list)
    resectable: Optional[bool] = None
    symptoms: list[str] = Field(default_factory=list)

    prior_surgery: Optional[bool] = None
    prior_radiation: Optional[bool] = None
    prior_systemic_therapy: list[str] = Field(default_factory=list)


class Demographics(BaseModel):
    age: Optional[int] = None
    sex: Optional[str] = None
    location: Optional[str] = None


class PerformanceStatus(BaseModel):
    ecog: Optional[int] = None


class Diagnosis(BaseModel):
    # Validated against app.core.cancer_types.CANCER_TYPES by profile_builder,
    # not a Literal here -- adding a cancer type is then a data change, not a
    # type change.
    cancer_type: str
    histology: Optional[str] = None
    stage_group: Optional[str] = None
    tnm: Optional[str] = None
    disease_setting: Optional[str] = None


class Biomarker(BaseModel):
    name: str
    status: BiomarkerStatus
    detail: Optional[str] = None


class PriorTreatment(BaseModel):
    line_of_therapy: Optional[str] = None
    surgery: Optional[bool] = None
    radiation: Optional[bool] = None
    systemic_therapy: list[str] = Field(default_factory=list)


class ClinicalStatus(BaseModel):
    metastatic_sites: list[str] = Field(default_factory=list)
    resectable: Optional[bool] = None
    symptoms: list[str] = Field(default_factory=list)


class PatientProfile(BaseModel):
    """Normalized, agent-agnostic patient profile (spec SS8, REQ-PROF-1..3)."""

    profile_id: str
    region: GuidelineRegion = "global"
    demographics: Demographics
    performance_status: PerformanceStatus
    diagnosis: Diagnosis
    biomarkers: list[Biomarker]
    prior_treatment: PriorTreatment
    clinical_status: ClinicalStatus
    data_completeness: Literal["complete", "partial"]

    # Beyond the illustrative SS8 schema: surfaces REQ-F-5 "flag unrecognized
    # values" results back to the caller without blocking generation.
    validation_warnings: list[str] = Field(default_factory=list)
