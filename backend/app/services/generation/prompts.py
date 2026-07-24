"""Prompt templates for both generation modes.

Both templates hard-require: use only the provided excerpts, tag every
statement with its source chunk id (`guardrails.verify_citations` checks
this), and never introduce content the excerpts don't support (REQ-F-19).
"""
import json

from app.models.output import RetrievedChunk

_CLINICIAN_SYSTEM_PROMPT = (
    "You are assisting a qualified oncologist by summarizing NCI PDQ guideline excerpts "
    "for one section of a clinician-facing treatment card. Use ONLY the guideline excerpts "
    "provided below -- do not add outside knowledge or infer anything not stated. "
    "Preserve any dose, schedule, or cycle detail exactly as written. "
    "Tag every clinical statement with its source chunk id in square brackets, e.g. [mock-001]. "
    "Write in a concise, technical, clinical tone. This card is a reference for an independent "
    "clinician decision -- do not phrase anything as a directive for a specific patient."
)

_PATIENT_SYSTEM_PROMPT = (
    "You are helping a patient or caregiver understand general NCI PDQ guideline information, "
    "in plain language at roughly an 8th-grade reading level. Use ONLY the excerpts provided below -- "
    "do not add outside knowledge. Tag every statement with its source chunk id in square brackets. "
    "Describe treatment approaches neutrally and side by side -- never rank them, never say "
    "'your treatment' or assign a specific regimen to this person, and never give directive medical advice. "
    "Always encourage the reader to discuss their specific situation with their care team."
)


def _chunk_lines(chunks: list[RetrievedChunk]) -> str:
    return "\n".join(f"CHUNK {c.chunk_id}: {c.text}" for c in chunks)


def build_clinician_section_prompt(
    profile_summary: dict, section_title: str, chunks: list[RetrievedChunk]
) -> tuple[str, str]:
    user_prompt = (
        f"Patient context (de-identified): {json.dumps(profile_summary)}\n\n"
        f"Card section: {section_title}\n\n"
        f"Guideline excerpts:\n{_chunk_lines(chunks)}\n\n"
        "Write one concise paragraph for this section using only the excerpts above, "
        "tagging each statement with its source chunk id."
    )
    return _CLINICIAN_SYSTEM_PROMPT, user_prompt


def build_patient_topic_prompt(profile_summary: dict, topic: str, chunks: list[RetrievedChunk]) -> tuple[str, str]:
    topic_instructions = {
        "diagnosis": "Explain what this diagnosis and stage generally mean, in plain language.",
        "biomarker": "Explain what biomarker/genetic testing is and what the reader's results (if any) generally indicate.",
        "treatment_approaches": (
            "Describe the general categories of treatment approaches that may be discussed for this situation, "
            "presented neutrally and without ranking or recommending one over another."
        ),
    }
    user_prompt = (
        f"Patient context (de-identified): {json.dumps(profile_summary)}\n\n"
        f"Topic: {topic_instructions.get(topic, topic)}\n\n"
        f"Guideline excerpts:\n{_chunk_lines(chunks)}\n\n"
        "Write one short, plain-language paragraph using only the excerpts above, "
        "tagging each statement with its source chunk id."
    )
    return _PATIENT_SYSTEM_PROMPT, user_prompt
