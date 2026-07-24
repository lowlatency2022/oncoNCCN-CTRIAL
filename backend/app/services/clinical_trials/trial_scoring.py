"""Scores and ranks trial candidates against a PatientProfile.

CT.gov's own keyword filter (trials_client._build_term) handles cheap
server-side recall; this module reranks that candidate pool locally so the
trials shown first are the ones that actually fit the patient's structured
profile. Two signals, combined:

- Structured match: regex checks of eligibility/summary text against the
  profile's biomarkers, disease setting, stage, ECOG, age, and prior therapy.
  Weighted highest since it's explainable and grounded in this app's closed
  vocab (see data/vocab/*.json) rather than free-text similarity.
- BM25 lexical relevance: a lightweight, local, no-embedding fallback signal
  over the trial's free text. Trials are fetched live per request (not
  pre-indexed like the NCCN corpus), so dense embeddings would add latency
  and cost for little gain over BM25 on this short, keyword-dense text.

Every check that skips (missing profile field, or nothing found in the
trial's text) contributes nothing to either points or max_points -- it's
treated as "no signal" rather than a penalty, mirroring the "no chunks ->
deterministic fallback, don't block" pattern used in retrieval/generation.
Nothing is dropped for scoring low; matches and conflicts are both surfaced
via match_reasons / exclusion_flags so a clinician can judge for themself.
"""
import re

from rank_bm25 import BM25Okapi

from app.core.cancer_types import CANCER_TYPES
from app.models.patient_profile import PatientProfile
from app.models.trials import TrialMatch

STRUCTURED_WEIGHT = 0.65
BM25_WEIGHT = 0.35

_DISEASE_SETTING_KEYWORDS: dict[str, list[str]] = {
    "newly_diagnosed": ["newly diagnosed", "treatment-naive", "treatment naive"],
    "adjuvant": ["adjuvant"],
    "neoadjuvant": ["neoadjuvant", "preoperative"],
    "metastatic": ["metastatic", "advanced disease", "stage iv"],
    "recurrent": ["recurrent", "relapsed"],
}


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _find_biomarker_mentions(text: str, name: str) -> set[str]:
    mentions = {m.group(1).lower() for m in re.finditer(rf"{re.escape(name)}[\s\-]{{0,3}}(positive|negative)", text, re.IGNORECASE)}
    if name != "Ki-67":
        for m in re.finditer(rf"{re.escape(name)}\s*(\+|-)(?![a-zA-Z0-9])", text):
            mentions.add("positive" if m.group(1) == "+" else "negative")
    return mentions


def _extract_exclusion_section(text: str) -> str:
    match = re.search(r"exclusion criteria[:\s]*(.*)", text, re.IGNORECASE | re.DOTALL)
    return match.group(1) if match else ""


def _structured_match(profile: PatientProfile, trial: TrialMatch) -> tuple[float, float, list[str], list[str]]:
    text = f"{trial.brief_summary or ''}\n{trial.eligibility_criteria or ''}"
    lower = text.lower()
    points = 0.0
    max_points = 0.0
    reasons: list[str] = []
    exclusions: list[str] = []

    for b in profile.biomarkers:
        if b.status == "unknown":
            continue
        mentions = _find_biomarker_mentions(text, b.name)
        if not mentions:
            continue
        max_points += 1
        if b.status in mentions:
            points += 1
            reasons.append(f"{b.name} {b.status} status matches trial criteria")
        else:
            exclusions.append(f"Trial criteria reference {b.name} status that may conflict with patient's {b.status} result")

    diag = profile.diagnosis
    if diag.disease_setting:
        keywords = _DISEASE_SETTING_KEYWORDS.get(diag.disease_setting, [])
        if keywords and any(kw in lower for kw in keywords):
            points += 1
            max_points += 1
            reasons.append(f"Trial targets {diag.disease_setting.replace('_', ' ')} disease setting")

    if diag.stage_group and re.search(rf"\bstage\s*{re.escape(diag.stage_group)}\b", text, re.IGNORECASE):
        points += 1
        max_points += 1
        reasons.append(f"Trial references stage {diag.stage_group}")

    ecog = profile.performance_status.ecog
    if ecog is not None:
        match = re.search(r"ECOG.{0,40}?(\d)(?:\s*(?:-|to)\s*(\d))?", text, re.IGNORECASE)
        if match:
            upper = max(int(g) for g in match.groups() if g)
            max_points += 1
            if ecog <= upper:
                points += 1
                reasons.append(f"Patient ECOG {ecog} is within the trial's stated ECOG {upper} threshold")
            else:
                exclusions.append(f"Trial states an ECOG threshold of {upper}; patient ECOG is {ecog}")

    age = profile.demographics.age
    if age is not None:
        match = re.search(r"(\d{1,3})\s*years?\s*(?:of age)?\s*(?:or\s*(?:older|above))", text, re.IGNORECASE)
        if match:
            min_age = int(match.group(1))
            max_points += 1
            if age >= min_age:
                points += 1
                reasons.append(f"Patient age {age} meets the trial's minimum age of {min_age}")
            else:
                exclusions.append(f"Trial requires age {min_age}+; patient is {age}")

    exclusion_section = _extract_exclusion_section(text)
    if exclusion_section:
        for therapy in profile.prior_treatment.systemic_therapy:
            if therapy and re.search(re.escape(therapy), exclusion_section, re.IGNORECASE):
                max_points += 1
                exclusions.append(f"Trial exclusion criteria may reference prior therapy: {therapy}")

    return points, max_points, reasons, exclusions


def _query_tokens(profile: PatientProfile) -> list[str]:
    diag = profile.diagnosis
    parts: list[str] = CANCER_TYPES[diag.cancer_type].display_name.split()
    if diag.histology:
        parts.append(diag.histology)
    if diag.disease_setting:
        parts.append(diag.disease_setting)
    if diag.stage_group:
        parts.append(f"stage {diag.stage_group}")
    for b in profile.biomarkers:
        if b.status != "unknown":
            parts.append(f"{b.name} {b.status}")
    if profile.prior_treatment.line_of_therapy:
        parts.append(profile.prior_treatment.line_of_therapy)
    parts.extend(profile.prior_treatment.systemic_therapy)
    parts.extend(profile.clinical_status.symptoms)
    parts.extend(profile.clinical_status.metastatic_sites)
    return _tokenize(" ".join(p for p in parts if p))


def _bm25_scores(profile: PatientProfile, trials: list[TrialMatch]) -> list[float]:
    corpus = [_tokenize(f"{t.brief_summary or ''} {t.eligibility_criteria or ''}") for t in trials]
    if not any(corpus):
        return [0.0] * len(trials)

    query = _query_tokens(profile)
    if not query:
        return [0.0] * len(trials)

    raw_scores = BM25Okapi(corpus).get_scores(query)
    max_score = max(raw_scores) if len(raw_scores) else 0.0
    if max_score <= 0:
        return [0.0] * len(trials)
    return [s / max_score for s in raw_scores]


def score_trials(profile: PatientProfile, trials: list[TrialMatch]) -> list[TrialMatch]:
    """Populates score/match_reasons/exclusion_flags on each trial and
    returns them sorted by score descending. Nothing is dropped."""
    if not trials:
        return trials

    structured_results = [_structured_match(profile, t) for t in trials]
    bm25_scores = _bm25_scores(profile, trials)

    for trial, (points, max_points, reasons, exclusions), bm25 in zip(trials, structured_results, bm25_scores):
        structured_norm = (points / max_points) if max_points else 0.5
        trial.score = round(STRUCTURED_WEIGHT * structured_norm + BM25_WEIGHT * bm25, 4)
        trial.match_reasons = reasons
        trial.exclusion_flags = exclusions

    trials.sort(key=lambda t: t.score, reverse=True)
    return trials
