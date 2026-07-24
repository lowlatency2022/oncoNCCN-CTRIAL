"""Turns a PatientProfile + a target card section / patient topic into a
Chroma query: semantic text plus a metadata `where` filter (REQ-F-6/7).

Sections that don't depend on line-of-therapy/biomarker (radiation,
surgical_recommendation, follow_up_surveillance, clinical_pearls) only
filter on histology + stage. `biomarker_guided_therapy` and the two
regimen sections additionally filter on line of therapy and biomarker.
"""
from app.core.cancer_types import CANCER_TYPES
from app.models.patient_profile import PatientProfile

# Section types that only need histology + stage scoping.
_STAGE_ONLY_SECTIONS = {"radiation", "surgical_recommendation", "follow_up_surveillance", "clinical_pearls"}
_REGIMEN_SECTIONS = {"category_1_preferred", "category_2a_alternatives"}


def positive_actionable_biomarkers(profile: PatientProfile) -> list[str]:
    """Positive receptor-status biomarkers, excluding Ki-67 (which is a
    continuous proliferation-index marker, not a yes/no actionable receptor)."""
    return [b.name for b in profile.biomarkers if b.status == "positive" and b.name != "Ki-67"]


def _and(clauses: list[dict]) -> dict:
    return clauses[0] if len(clauses) == 1 else {"$and": clauses}


def _region_clause(profile: PatientProfile) -> dict:
    """region="global" (default) sees only the global corpus; region="india"
    adds the ICMR consensus-document content on top of it. Every chunk is
    tagged region="global" or region="india" -- see
    scripts/backfill_region_metadata.py for why pre-existing chunks needed
    retroactive tagging before this filter could be added safely."""
    return {"region": {"$in": [profile.region, "global"]}}


def _cancer_type_clause(profile: PatientProfile) -> dict:
    """Every chunk is tagged with the cancer type its guideline content covers --
    scopes retrieval to the profile's disease so an NSCLC query never surfaces
    breast content and vice versa."""
    return {"cancer_type": profile.diagnosis.cancer_type}


def build_section_query(profile: PatientProfile, section_key: str, guideline_version: str) -> tuple[str, dict]:
    """For every clinician-card section except biomarker_guided_therapy."""
    diag = profile.diagnosis
    text_parts = [
        CANCER_TYPES[diag.cancer_type].display_name,
        diag.histology,
        f"stage {diag.stage_group}" if diag.stage_group else None,
        section_key.replace("_", " "),
    ]
    clauses = [
        {"guideline_version": guideline_version},
        {"section_type": section_key},
        _region_clause(profile),
        _cancer_type_clause(profile),
    ]

    if diag.histology:
        clauses.append({"histology": {"$in": [diag.histology, "any"]}})
    if diag.stage_group:
        clauses.append({"stage_group": {"$in": [diag.stage_group, "any"]}})

    if section_key in _REGIMEN_SECTIONS:
        line = profile.prior_treatment.line_of_therapy
        if line:
            clauses.append({"line_of_therapy": {"$in": [line, "any"]}})
            text_parts.append(line)

        positive = positive_actionable_biomarkers(profile)
        if positive:
            clauses.append({"biomarker": {"$in": [*positive, "any"]}})
            text_parts.extend(positive)
        else:
            clauses.append({"biomarker": {"$in": ["none", "any"]}})

    return " ".join(p for p in text_parts if p), _and(clauses)


def build_biomarker_guided_query(
    profile: PatientProfile, biomarker_name: str, guideline_version: str
) -> tuple[str, dict]:
    """biomarker_guided_therapy is retrieved once per positive actionable
    biomarker -- these chunks are marker-specific, no "any" fallback."""
    diag = profile.diagnosis
    display_name = CANCER_TYPES[diag.cancer_type].display_name
    text = f"{display_name} {diag.histology or ''} biomarker guided therapy {biomarker_name}".strip()
    clauses = [
        {"guideline_version": guideline_version},
        {"section_type": "biomarker_guided_therapy"},
        {"biomarker": biomarker_name},
        _region_clause(profile),
        _cancer_type_clause(profile),
    ]
    if diag.histology:
        clauses.append({"histology": {"$in": [diag.histology, "any"]}})
    if diag.stage_group:
        clauses.append({"stage_group": {"$in": [diag.stage_group, "any"]}})
    return text, _and(clauses)


def build_patient_query(profile: PatientProfile, topic: str, guideline_version: str) -> tuple[str, dict]:
    """topic in {"diagnosis", "biomarker", "treatment_approaches"}."""
    diag = profile.diagnosis
    clauses = [
        {"guideline_version": guideline_version},
        {"section_type": "patient_explanation"},
        {"topic": topic},
        _region_clause(profile),
        _cancer_type_clause(profile),
    ]
    text_parts = [CANCER_TYPES[diag.cancer_type].display_name, topic.replace("_", " "), diag.histology, diag.stage_group]

    if topic in ("diagnosis",) and diag.stage_group:
        clauses.append({"stage_group": {"$in": [diag.stage_group, "any"]}})
    if topic == "treatment_approaches":
        if diag.histology:
            clauses.append({"histology": {"$in": [diag.histology, "any"]}})
        if diag.stage_group:
            clauses.append({"stage_group": {"$in": [diag.stage_group, "any"]}})
    if topic == "biomarker":
        positive = positive_actionable_biomarkers(profile)
        clauses.append({"biomarker": {"$in": [*positive, "any"]}} if positive else {"biomarker": "any"})

    return " ".join(p for p in text_parts if p), _and(clauses)
