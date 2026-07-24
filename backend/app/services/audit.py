"""Append-only JSONL audit log -- one record per generation, covering the
exact inputs, retrieved chunks, guideline version, prompts, and output
(REQ-F-21, REQ-NF-4, REQ-DP-3)."""
import json

from app.core.config import get_settings
from app.models.patient_profile import PatientProfile
from app.utils.ids import utc_now_iso


def log_generation(
    *,
    audit_id: str,
    mode: str,
    profile: PatientProfile,
    retrieved: dict,
    prompts: dict,
    guideline_version: str,
    final_output: dict,
    guardrail_flags: list[str],
) -> None:
    settings = get_settings()
    settings.audit_log_dir.mkdir(parents=True, exist_ok=True)

    record = {
        "audit_id": audit_id,
        "timestamp": utc_now_iso(),
        "mode": mode,
        "guideline_version": guideline_version,
        "profile": profile.model_dump(),
        "retrieved_chunks": retrieved,
        "prompts": prompts,
        "final_output": final_output,
        "guardrail_flags": guardrail_flags,
    }

    log_path = settings.audit_log_dir / "audit.jsonl"
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
