"""Post-generation guardrails, layered on top of the prompt-level rules in
app/services/generation/prompts.py.

These are deliberately simple and legible: they flag problems into the
audit record and API response rather than trying to silently rewrite model
output. `scan_prescriptive_language` in particular is a heuristic
defense-in-depth check, not a substitute for REQ-VAL-3's human review.
"""
import re

_CITATION_PATTERN = re.compile(r"\[([a-zA-Z0-9_\-]+)\]")

_PRESCRIPTIVE_PATTERNS = [
    re.compile(r"\byour treatment\b", re.I),
    re.compile(r"\byou should (?:take|receive|start|be given)\b", re.I),
    re.compile(r"\bwe recommend you\b", re.I),
    re.compile(r"\bthe best (?:option|treatment|regimen) for you\b", re.I),
    re.compile(r"\byou will be (?:given|started on)\b", re.I),
]


def verify_citations(text: str, valid_chunk_ids: set[str]) -> tuple[str, list[str]]:
    """Flags any cited chunk id that wasn't actually in this section's
    retrieved set -- catches fabricated citations (REQ-F-19). Returns the
    text unchanged plus a list of human-readable flags."""
    flags = []
    for cited_id in sorted(set(_CITATION_PATTERN.findall(text))):
        if cited_id not in valid_chunk_ids:
            flags.append(f"cited unknown chunk id '{cited_id}'")
    return text, flags


def scan_prescriptive_language(text: str) -> tuple[str, list[str]]:
    """Heuristic scan for prescriptive phrasing in patient-mode output
    (REQ-F-17)."""
    flags = [f"possible prescriptive phrasing: /{p.pattern}/" for p in _PRESCRIPTIVE_PATTERNS if p.search(text)]
    return text, flags
