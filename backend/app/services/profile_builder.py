"""Builds the shared PatientProfile (spec SS8) from a RawFormInput.

Two entry points share this one function: the clinician endpoint calls it
with `strict=True` (REQ-F-3: histology, stage, biomarkers, line of therapy,
ECOG required), the patient endpoint calls it with `strict=False` (REQ-F-4:
tolerant of missing/uncertain fields). Controlled-vocabulary mismatches never
block generation -- they're surfaced as `validation_warnings` (REQ-F-5).
"""
import json
from functools import lru_cache

from app.core.cancer_types import CANCER_TYPES
from app.core.config import get_settings
from app.models.patient_profile import (
    Biomarker,
    ClinicalStatus,
    Demographics,
    Diagnosis,
    PatientProfile,
    PerformanceStatus,
    PriorTreatment,
    RawFormInput,
)
from app.models.vocab import VocabResponse
from app.utils.errors import ProfileValidationError
from app.utils.ids import new_id


def _load_json_list(path) -> list[str]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


@lru_cache
def get_vocab(cancer_type: str) -> VocabResponse:
    """histology/biomarkers are cancer-type-specific (backend/data/vocab/cancer_types/<key>.json);
    stage_groups/lines_of_therapy/disease_settings are shared across cancer types."""
    if cancer_type not in CANCER_TYPES:
        raise ProfileValidationError(["cancer_type"])

    vocab_dir = get_settings().vocab_dir
    with open(vocab_dir / "cancer_types" / f"{cancer_type}.json", encoding="utf-8") as f:
        per_type = json.load(f)

    return VocabResponse(
        histology=per_type["histology"],
        biomarkers=per_type["biomarkers"],
        stage_groups=_load_json_list(vocab_dir / "stage_groups.json"),
        lines_of_therapy=_load_json_list(vocab_dir / "lines_of_therapy.json"),
        disease_settings=_load_json_list(vocab_dir / "disease_settings.json"),
    )


def _check_vocab(value: str | None, allowed: list[str], field: str, warnings: list[str]) -> None:
    if value is not None and value not in allowed:
        warnings.append(f"'{value}' is not a recognized {field} value")


def _required_fields_missing(raw: RawFormInput) -> list[str]:
    missing = []
    if not raw.histology:
        missing.append("histology")
    if not raw.stage_group:
        missing.append("stage_group")
    if not raw.biomarkers:
        missing.append("biomarkers")
    if not raw.line_of_therapy:
        missing.append("line_of_therapy")
    if raw.ecog is None:
        missing.append("ecog")
    return missing


def build_profile(raw: RawFormInput, *, strict: bool) -> PatientProfile:
    # cancer_type is required in both modes (unlike histology/stage, which
    # patient mode tolerates missing) -- there's no meaningful default across
    # 11 supported cancer types, and vocab/retrieval can't run without it.
    if not raw.cancer_type or raw.cancer_type not in CANCER_TYPES:
        raise ProfileValidationError(["cancer_type"])

    if strict:
        missing = _required_fields_missing(raw)
        if missing:
            raise ProfileValidationError(missing)

    vocab = get_vocab(raw.cancer_type)
    warnings: list[str] = []
    _check_vocab(raw.histology, vocab.histology, "histology", warnings)
    _check_vocab(raw.stage_group, vocab.stage_groups, "stage_group", warnings)
    _check_vocab(raw.disease_setting, vocab.disease_settings, "disease_setting", warnings)
    _check_vocab(raw.line_of_therapy, vocab.lines_of_therapy, "line_of_therapy", warnings)
    for b in raw.biomarkers:
        _check_vocab(b.name, vocab.biomarkers, "biomarker", warnings)

    is_complete = bool(
        raw.histology and raw.stage_group and raw.biomarkers and raw.line_of_therapy and raw.ecog is not None
    )

    return PatientProfile(
        profile_id=new_id("profile"),
        region=raw.region,
        demographics=Demographics(age=raw.age, sex=raw.sex, location=raw.location),
        performance_status=PerformanceStatus(ecog=raw.ecog),
        diagnosis=Diagnosis(
            cancer_type=raw.cancer_type,
            histology=raw.histology,
            stage_group=raw.stage_group,
            tnm=raw.tnm,
            disease_setting=raw.disease_setting,
        ),
        biomarkers=[Biomarker(name=b.name, status=b.status, detail=b.detail) for b in raw.biomarkers],
        prior_treatment=PriorTreatment(
            line_of_therapy=raw.line_of_therapy,
            surgery=raw.prior_surgery,
            radiation=raw.prior_radiation,
            systemic_therapy=raw.prior_systemic_therapy,
        ),
        clinical_status=ClinicalStatus(
            metastatic_sites=raw.metastatic_sites,
            resectable=raw.resectable,
            symptoms=raw.symptoms,
        ),
        data_completeness="complete" if is_complete else "partial",
        validation_warnings=warnings,
    )
