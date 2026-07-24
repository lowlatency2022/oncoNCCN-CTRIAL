"""Builds the patient-mode explanation (REQ-F-15..18): plain language,
non-prescriptive, always deferring to the care team."""
from app.core.cancer_types import CANCER_TYPES
from app.models.output import GroundingMeta, PatientExplanationResponse, TreatmentApproach
from app.models.patient_profile import PatientProfile
from app.services import guardrails
from app.services.audit import log_generation
from app.services.generation import prompts
from app.services.generation.llm_client import get_llm_client
from app.services.retrieval.retriever import retrieve_patient_topics
from app.utils.deidentify import to_deidentified_summary
from app.utils.ids import new_id

DISCLAIMER = (
    "This is general educational information based on NCI PDQ guideline content, not medical advice, "
    "and is not a recommendation for your specific care. Please discuss your diagnosis, test results, and "
    "treatment options with your own care team."
)

_NOT_ENOUGH_INFO_TEXT = (
    "Not enough information was retrieved to explain this in detail yet. Please ask your care team, "
    "and consider providing more details (e.g. biomarker test results, exact stage) for a fuller explanation."
)

def generate_patient_explanation(profile: PatientProfile) -> PatientExplanationResponse:
    guideline_version = CANCER_TYPES[profile.diagnosis.cancer_type].guideline_version
    llm = get_llm_client()
    profile_summary = to_deidentified_summary(profile)

    retrieved = retrieve_patient_topics(profile)
    all_flags: list[str] = []
    prompt_log: dict[str, dict] = {}
    topic_text: dict[str, str] = {}
    topic_citations: dict[str, list] = {}

    for topic, chunks in retrieved.items():
        if not chunks:
            topic_text[topic] = _NOT_ENOUGH_INFO_TEXT
            topic_citations[topic] = []
            continue

        system_prompt, user_prompt = prompts.build_patient_topic_prompt(profile_summary, topic, chunks)
        raw_output = llm.complete(system_prompt, user_prompt)
        content, citation_flags = guardrails.verify_citations(raw_output, {c.chunk_id for c in chunks})
        content, prescriptive_flags = guardrails.scan_prescriptive_language(content)

        all_flags.extend(f"{topic}: {flag}" for flag in [*citation_flags, *prescriptive_flags])
        prompt_log[topic] = {"system": system_prompt, "user": user_prompt, "raw_output": raw_output}
        topic_text[topic] = content
        topic_citations[topic] = [c.citation for c in chunks]

    treatment_approaches = [
        TreatmentApproach(
            summary=topic_text["treatment_approaches"],
            citations=topic_citations["treatment_approaches"],
        )
    ]

    data_completeness_note = None
    if profile.data_completeness == "partial":
        data_completeness_note = (
            "This explanation is based on partial information. Providing additional details "
            "(e.g. biomarker test results, exact stage) would allow a fuller explanation."
        )

    questions = _build_questions_for_care_team(profile)
    total_chunks_used = sum(len(chunks) for chunks in retrieved.values())
    audit_id = new_id("audit")

    log_generation(
        audit_id=audit_id,
        mode="patient",
        profile=profile,
        retrieved={key: [c.model_dump() for c in chunks] for key, chunks in retrieved.items()},
        prompts=prompt_log,
        guideline_version=guideline_version,
        final_output={
            "diagnosis_explanation": topic_text["diagnosis"],
            "biomarker_explanation": topic_text["biomarker"],
            "treatment_approaches": topic_text["treatment_approaches"],
            "questions_for_care_team": questions,
        },
        guardrail_flags=all_flags,
    )

    return PatientExplanationResponse(
        profile=profile,
        diagnosis_explanation=topic_text["diagnosis"],
        biomarker_explanation=topic_text["biomarker"],
        treatment_approaches=treatment_approaches,
        questions_for_care_team=questions,
        disclaimer=DISCLAIMER,
        data_completeness_note=data_completeness_note,
        grounding=GroundingMeta(
            total_chunks_used=total_chunks_used,
            guideline_version=guideline_version,
            audit_id=audit_id,
        ),
        guardrail_flags=all_flags,
    )


def _build_questions_for_care_team(profile: PatientProfile) -> list[str]:
    """Deterministic, heuristic question list (REQ-F-16) -- not LLM-generated,
    so there's no hallucination risk in this part of the output."""
    diag = profile.diagnosis
    questions = ["What are all the treatment approaches available for my specific situation, and how do they compare?"]

    if not profile.biomarkers:
        questions.append("Have biomarker (genetic/molecular) tests been done on my tumor, and if not, should they be?")
    else:
        questions.append("What do my biomarker test results mean for my treatment options?")

    if diag.stage_group:
        questions.append(f"What does my stage ({diag.stage_group}) mean for my prognosis and treatment goals?")

    questions.append("What side effects should I expect from the approaches we discuss, and how are they managed?")
    questions.append("Are there any clinical trials I might be eligible for?")
    return questions
