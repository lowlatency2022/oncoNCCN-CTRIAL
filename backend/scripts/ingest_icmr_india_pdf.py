"""Extracts, chunks, and ingests the ICMR "Consensus Document for Management
of Breast Cancer" (2016) PDF in backend/data/breast_cancer.pdf/Breast_Cancer.pdf
into the same Chroma collection used by scripts/ingest_corpus.py.

Unlike the NCCN patient-guide PDFs, this is a single-column government-of-India
(Indian Council of Medical Research) clinical consensus document -- simple
extract_text() gives clean reading order, no column reconstruction needed.

Chunks are tagged with "region": "india" metadata. query_builder.py adds a
region clause ({"region": {"$in": [profile.region, "global"]}}) to every
query, so a profile with region="india" pulls this content plus global
content, while region="global" (the default) excludes it. See
scripts/backfill_region_metadata.py, which retroactively tags the older
PDQ/NCCN chunks (which predate this field) as region="global" so they don't
silently drop out of results once the filter is in place.

Scope note: as with ingest_nccn_patient_pdfs.py, this never assigns
category_1_preferred/category_2a_alternatives -- ICMR's consensus wording
doesn't use NCCN's Category 1/2A evidence grading, so mapping into those
slots would be an unsupported inference. Content goes to clinical_pearls /
patient_explanation / radiation / surgical_recommendation / follow_up_surveillance
instead.

Usage (from backend/):
    python scripts/ingest_icmr_india_pdf.py
"""
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import pdfplumber

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.cancer_types import CANCER_TYPES  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.services.retrieval.chroma_client import get_collection  # noqa: E402

PDF_PATH = Path(__file__).resolve().parents[1] / "data" / "breast_cancer.pdf" / "Breast_Cancer.pdf"
OUT_JSON = Path(__file__).resolve().parents[1] / "data" / "corpus" / "icmr_india_breast_v1.json"
GUIDELINE_NAME = "ICMR Consensus Document for Management of Breast Cancer (2016)"

FOOTER_PATTERN = re.compile(r"^\d{1,3}\s+Consensus Document for Management of Breast Cancer\s*$")

# bucket -> list of (section_type, topic, biomarker) output records (2 records
# duplicate the same text under a clinician section_type and a patient-mode topic).
BUCKETS: dict[str, list[tuple[str, str, str]]] = {
    "pearls": [("clinical_pearls", "n/a", "any")],
    "diag": [("patient_explanation", "diagnosis", "any"), ("clinical_pearls", "n/a", "any")],
    "treatment": [("patient_explanation", "treatment_approaches", "any"), ("clinical_pearls", "n/a", "any")],
    "biomarker": [("patient_explanation", "biomarker", "any"), ("clinical_pearls", "n/a", "any")],
    "surgical": [("surgical_recommendation", "n/a", "any")],
    "radiation": [("radiation", "n/a", "any")],
    "followup": [("follow_up_surveillance", "n/a", "any")],
}


@dataclass
class Chapter:
    slug: str
    title: str
    start_idx: int
    end_idx: int
    bucket: str
    stage_groups_override: list[str] | None = None


CHAPTERS: list[Chapter] = [
    Chapter("intro", "Breast Cancer in India and Need for Management Guidelines", 11, 12, "pearls"),
    Chapter("epi", "Breast Cancer Epidemiology and Screening", 13, 13, "diag"),
    Chapter("staging", "Breast Cancer Staging & Prognostic Criteria", 14, 15, "diag"),
    Chapter("workup", "Diagnostic Evaluation and Staging Work Up", 16, 18, "diag"),
    Chapter("management", "Management of Breast Cancer", 19, 22, "treatment"),
    Chapter("surgery", "Surgery for Breast Cancer", 23, 23, "surgical", stage_groups_override=["0", "I", "II", "III"]),
    Chapter("histopath", "Histopathological Evaluation and Reporting", 24, 26, "biomarker"),
    Chapter("systemic", "Systemic Therapy", 27, 28, "treatment"),
    Chapter("radiotherapy", "Radiotherapy", 29, 30, "radiation", stage_groups_override=["0", "I", "II", "III"]),
    Chapter("followup", "Follow Up", 31, 31, "followup", stage_groups_override=["0", "I", "II", "III"]),
    Chapter("metastatic", "Metastatic Breast Cancer", 32, 34, "treatment", stage_groups_override=["IV"]),
    Chapter("hereditary", "Hereditary Breast Cancer", 35, 36, "biomarker"),
    # Chapter 13 "Research Issues" (idx37) and Chapter 14 "Bibliography" (idx38+)
    # are intentionally excluded -- research prompts / reference list, no
    # clinical guidance content to ground on.
]


def clean_page_text(raw: str) -> str:
    kept = [line.strip() for line in raw.splitlines() if line.strip() and not FOOTER_PATTERN.match(line.strip())]
    return "\n".join(kept)


def chunk_text(text: str, target_len: int = 900, max_len: int = 1300) -> list[str]:
    paragraphs = [p.strip() for p in re.split(r"\n{1,}", text) if p.strip()]
    chunks: list[str] = []
    current: list[str] = []
    current_len = 0
    for para in paragraphs:
        if current_len + len(para) > max_len and current:
            chunks.append(" ".join(current))
            current, current_len = [], 0
        current.append(para)
        current_len += len(para) + 1
        if current_len >= target_len:
            chunks.append(" ".join(current))
            current, current_len = [], 0
    if current:
        chunks.append(" ".join(current))
    return [c for c in chunks if len(c) > 40]


def build_chunks(pdf: "pdfplumber.PDF", guideline_version: str) -> list[dict]:
    records: list[dict] = []
    for chapter in CHAPTERS:
        pages_text = [pdf.pages[i].extract_text() or "" for i in range(chapter.start_idx, chapter.end_idx + 1)]
        chapter_text = clean_page_text("\n".join(pages_text))
        stage_groups = chapter.stage_groups_override or ["any"]
        outputs = BUCKETS[chapter.bucket]

        pieces = chunk_text(chapter_text)
        for piece_idx, piece in enumerate(pieces):
            for out_idx, (section_type, topic, biomarker) in enumerate(outputs):
                for stage_group in stage_groups:
                    chunk_id = f"icmr-{chapter.slug}-{piece_idx:02d}-{out_idx}-{stage_group.lower()}"
                    records.append(
                        {
                            "chunk_id": chunk_id,
                            "cancer_type": "breast",
                            "guideline_name": GUIDELINE_NAME,
                            "guideline_version": guideline_version,
                            "section": chapter.title,
                            "section_type": section_type,
                            "evidence_category": "n/a",
                            "histology": "any",
                            "stage_group": stage_group,
                            "line_of_therapy": "any",
                            "biomarker": biomarker,
                            "topic": topic,
                            "region": "india",
                            "text": piece,
                        }
                    )
    return records


def main() -> None:
    settings = get_settings()
    guideline_version = CANCER_TYPES["breast"].guideline_version
    with pdfplumber.open(PDF_PATH) as pdf:
        chunks = build_chunks(pdf, guideline_version)

    ids = [c["chunk_id"] for c in chunks]
    if len(ids) != len(set(ids)):
        dupes = {i for i in ids if ids.count(i) > 1}
        raise RuntimeError(f"Duplicate chunk_ids generated: {dupes}")

    output = {
        "guideline_name": GUIDELINE_NAME,
        "guideline_version": guideline_version,
        "cancer_type": "breast",
        "source_note": (
            "Real content extracted from the ICMR (Indian Council of Medical Research) "
            "Consensus Document for Management of Breast Cancer, 2016 -- a government-of-India "
            "clinical guideline, tagged region=india. Chunks never assign "
            "category_1_preferred/category_2a_alternatives (NCCN-specific evidence grading not "
            "stated in this source); content goes to clinical_pearls / patient_explanation / "
            "radiation / surgical_recommendation / follow_up_surveillance instead."
        ),
        "chunks": chunks,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    print(f"Wrote {len(chunks)} chunks to {OUT_JSON}")

    documents = [c["text"] for c in chunks]
    metadatas = [{k: v for k, v in c.items() if k not in ("chunk_id", "text")} for c in chunks]

    collection = get_collection()
    existing_ids = collection.get(include=[])["ids"]
    stale_ids = [i for i in existing_ids if i.startswith("icmr-")]
    if stale_ids:
        collection.delete(ids=stale_ids)

    collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
    print(f"Ingested {len(ids)} ICMR India chunks.")
    print(f"Collection '{settings.chroma_collection}' now has {collection.count()} total chunks.")


if __name__ == "__main__":
    main()
