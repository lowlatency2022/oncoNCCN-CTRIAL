"""Controlled-vocabulary response shape for GET /api/vocab (REQ-F-5), and the
cancer-type list for GET /api/cancer-types."""
from pydantic import BaseModel


class VocabResponse(BaseModel):
    histology: list[str]
    stage_groups: list[str]
    biomarkers: list[str]
    lines_of_therapy: list[str]
    disease_settings: list[str]


class CancerTypeInfo(BaseModel):
    key: str
    label: str
