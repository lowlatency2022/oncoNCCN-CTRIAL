"""Models for the ClinicalTrials.gov matching feature.

Kept separate from `output.py` (NCCN card/explanation responses) since trial
matches come from an external API, not the guideline retrieval pipeline.
"""
from typing import Optional

from pydantic import BaseModel, Field


class TrialLocation(BaseModel):
    facility: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None


class TrialMatch(BaseModel):
    nct_id: str
    title: str
    status: str
    brief_summary: Optional[str] = None
    eligibility_criteria: Optional[str] = None
    url: str
    locations: list[TrialLocation] = Field(default_factory=list)

    # Populated by trial_scoring.score_trials -- see app/services/clinical_trials/trial_scoring.py.
    score: float = 0.0
    match_reasons: list[str] = Field(default_factory=list)
    exclusion_flags: list[str] = Field(default_factory=list)


class TrialSearchResponse(BaseModel):
    trials: list[TrialMatch]
    query_used: str
    total_count: Optional[int] = None
    location_resolved: bool
