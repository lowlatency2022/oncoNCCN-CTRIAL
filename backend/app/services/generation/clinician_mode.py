"""Builds the clinician-mode treatment card (REQ-F-10..14)."""
from app.core.cancer_types import CANCER_TYPES
from app.models.output import (
    CLINICIAN_CARD_SECTIONS,
    NOT_SPECIFIED_TEXT,
    CardSection,
    ClinicianCardResponse,
    GroundingMeta,
)
from app.models.patient_profile import PatientProfile
from app.services import guardrails
from app.services.audit import log_generation
from app.services.generation import prompts
from app.services.generation.llm_client import get_llm_client
from app.services.retrieval.retriever import retrieve_clinician_sections
from app.utils.deidentify import to_deidentified_summary
from app.utils.ids import new_id


def generate_clinician_card(profile: PatientProfile) -> ClinicianCardResponse:
    guideline_version = CANCER_TYPES[profile.diagnosis.cancer_type].guideline_version
    llm = get_llm_client()
    profile_summary = to_deidentified_summary(profile)

    retrieved = retrieve_clinician_sections(profile)
    sections: list[CardSection] = []
    all_flags: list[str] = []
    prompt_log: dict[str, dict] = {}

    for section_key, title in CLINICIAN_CARD_SECTIONS:
        chunks = retrieved[section_key]

        if not chunks:
            # REQ-F-13: no retrieved content -> deterministic fallback, no LLM call.
            sections.append(
                CardSection(key=section_key, title=title, content=NOT_SPECIFIED_TEXT, citations=[], grounded=False)
            )
            continue

        system_prompt, user_prompt = prompts.build_clinician_section_prompt(profile_summary, title, chunks)
        raw_output = llm.complete(system_prompt, user_prompt)
        content, flags = guardrails.verify_citations(raw_output, {c.chunk_id for c in chunks})
        all_flags.extend(f"{section_key}: {flag}" for flag in flags)
        prompt_log[section_key] = {"system": system_prompt, "user": user_prompt, "raw_output": raw_output}

        sections.append(
            CardSection(
                key=section_key,
                title=title,
                content=content,
                citations=[c.citation for c in chunks],
                grounded=True,
            )
        )

    total_chunks_used = sum(len(chunks) for chunks in retrieved.values())
    audit_id = new_id("audit")

    log_generation(
        audit_id=audit_id,
        mode="clinician",
        profile=profile,
        retrieved={key: [c.model_dump() for c in chunks] for key, chunks in retrieved.items()},
        prompts=prompt_log,
        guideline_version=guideline_version,
        final_output={"sections": [s.model_dump() for s in sections]},
        guardrail_flags=all_flags,
    )

    return ClinicianCardResponse(
        profile=profile,
        sections=sections,
        grounding=GroundingMeta(
            total_chunks_used=total_chunks_used,
            guideline_version=guideline_version,
            audit_id=audit_id,
        ),
        guardrail_flags=all_flags,
    )
