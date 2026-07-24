"""Runs the per-section / per-topic Chroma queries and returns cited,
de-duplicated chunks (REQ-F-8/9). Each clinician-card section (and each
patient-mode topic) is retrieved independently so an empty result for one
section never blocks the others -- that's what lets REQ-F-13's
"Not specified in retrieved NCCN context" fallback be deterministic.
"""
from app.core.cancer_types import CANCER_TYPES
from app.core.config import get_settings
from app.models.output import Citation, RetrievedChunk
from app.models.patient_profile import PatientProfile
from app.services.retrieval import query_builder
from app.services.retrieval.chroma_client import get_collection


def _run_query(query_text: str, where: dict, top_k: int) -> list[RetrievedChunk]:
    collection = get_collection()
    if collection.count() == 0:
        return []

    result = collection.query(query_texts=[query_text], n_results=top_k, where=where)
    ids = result["ids"][0]
    documents = result["documents"][0]
    metadatas = result["metadatas"][0]
    distances = result["distances"][0] if result.get("distances") else [None] * len(ids)

    chunks = []
    for chunk_id, text, meta, distance in zip(ids, documents, metadatas, distances):
        chunks.append(
            RetrievedChunk(
                chunk_id=chunk_id,
                text=text,
                score=distance,
                citation=Citation(
                    guideline_name=meta["guideline_name"],
                    guideline_version=meta["guideline_version"],
                    section=meta["section"],
                    section_type=meta["section_type"],
                ),
            )
        )
    return chunks


def retrieve_clinician_sections(profile: PatientProfile) -> dict[str, list[RetrievedChunk]]:
    """Returns {section_key: [RetrievedChunk, ...]} for all 7 card sections."""
    settings = get_settings()
    guideline_version = CANCER_TYPES[profile.diagnosis.cancer_type].guideline_version
    from app.models.output import CLINICIAN_CARD_SECTIONS  # local import avoids a cycle at module load

    results: dict[str, list[RetrievedChunk]] = {}
    for section_key, _title in CLINICIAN_CARD_SECTIONS:
        if section_key == "biomarker_guided_therapy":
            results[section_key] = _retrieve_biomarker_guided(profile)
            continue

        query_text, where = query_builder.build_section_query(profile, section_key, guideline_version)
        results[section_key] = _run_query(query_text, where, settings.retrieval_top_k)

    return results


def _retrieve_biomarker_guided(profile: PatientProfile) -> list[RetrievedChunk]:
    settings = get_settings()
    guideline_version = CANCER_TYPES[profile.diagnosis.cancer_type].guideline_version
    positive = query_builder.positive_actionable_biomarkers(profile)
    if not positive:
        return []  # no actionable driver mutation -> nothing to guide on (realistic, not a bug)

    seen_ids: set[str] = set()
    chunks: list[RetrievedChunk] = []
    for biomarker_name in positive:
        query_text, where = query_builder.build_biomarker_guided_query(
            profile, biomarker_name, guideline_version
        )
        for chunk in _run_query(query_text, where, settings.retrieval_top_k):
            if chunk.chunk_id not in seen_ids:
                seen_ids.add(chunk.chunk_id)
                chunks.append(chunk)
    return chunks


def retrieve_patient_topics(profile: PatientProfile) -> dict[str, list[RetrievedChunk]]:
    """Returns {topic: [RetrievedChunk, ...]} for the 3 patient-mode topics."""
    settings = get_settings()
    guideline_version = CANCER_TYPES[profile.diagnosis.cancer_type].guideline_version
    results: dict[str, list[RetrievedChunk]] = {}
    for topic in ("diagnosis", "biomarker", "treatment_approaches"):
        query_text, where = query_builder.build_patient_query(profile, topic, guideline_version)
        results[topic] = _run_query(query_text, where, settings.retrieval_top_k)
    return results
