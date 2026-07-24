"""Extracts, chunks, and ingests the four NCCN Guidelines for Patients PDFs
in backend/data/breast_cancer.pdf/ into the same Chroma collection used by
scripts/ingest_corpus.py.

These PDFs are copyrighted NCCN patient-guide content (not public-domain like
the NCI PDQ corpus) -- see the "All rights reserved" notice on every page.
Ingesting them was an explicit, deliberate call made for local/personal use
of this project; see the source_note written into the output JSON.

Scope note: content here is only tagged into objective/descriptive buckets
(diagnosis, biomarker testing, radiation, surgical, follow-up, clinical
pearls, general patient explanations). It deliberately never assigns
"category_1_preferred" / "category_2a_alternatives" -- that NCCN evidence
grading (preferred vs. alternative regimen) isn't stated in the patient-guide
prose and can't be reliably inferred from it. That grading already lives in
the hand-curated NCI PDQ corpus (scripts/ingest_corpus.py).

Usage (from backend/):
    python scripts/ingest_nccn_patient_pdfs.py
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

PDF_DIR = Path(__file__).resolve().parents[1] / "data" / "breast_cancer.pdf"
OUT_JSON = Path(__file__).resolve().parents[1] / "data" / "corpus" / "nccn_patient_guides_v1.json"

FOOTER_PATTERNS = [
    re.compile(r"^NCCN Guidelines for Patients®?\s*$"),
    re.compile(r"^.+,\s*2026\s*\d*\s*$"),
    re.compile(r"^\d{1,3}$"),
]

# bucket name -> list of (section_type, topic, biomarker) output records.
# A bucket with 2 records intentionally duplicates the same source text under
# two section_types (e.g. a systemic-therapy paragraph serves both the
# clinician "Clinical Pearls" section and patient-mode "treatment_approaches").
BUCKETS: dict[str, list[tuple[str, str, str]]] = {
    "diag": [("patient_explanation", "diagnosis", "any")],
    "biomarker_er": [("patient_explanation", "biomarker", "ER")],
    "biomarker_any": [("patient_explanation", "biomarker", "any")],
    "radiation": [("radiation", "n/a", "any")],
    "surgical": [("surgical_recommendation", "n/a", "any")],
    "followup": [("follow_up_surveillance", "n/a", "any")],
    "systemic": [("clinical_pearls", "n/a", "any"), ("patient_explanation", "treatment_approaches", "any")],
    "systemic_her2": [("clinical_pearls", "n/a", "HER2"), ("patient_explanation", "treatment_approaches", "HER2")],
    "pearls": [("clinical_pearls", "n/a", "any")],
    "treatment_topic": [("patient_explanation", "treatment_approaches", "any")],
    "skip": [],
}

# (substring to match in a lowercased subheading, bucket name) -- checked in order.
KEYWORD_RULES: list[tuple[str, str]] = [
    ("your care team", "skip"),
    ("questions to ask", "skip"),
    ("key points", "skip"),
    ("radiation therapy", "radiation"),
    ("mastectomy", "surgical"),
    ("lumpectomy", "surgical"),
    ("lymph node", "surgical"),
    ("surgery options", "surgical"),
    ("surgery first", "surgical"),
    ("breast surgery", "surgical"),
    ("follow-up care", "followup"),
    ("monitoring", "followup"),
    ("estrogen receptor status", "biomarker_er"),
    ("genetic cancer risk testing", "biomarker_any"),
    ("her2", "systemic_her2"),
    ("endocrine therapy", "systemic"),
    ("chemotherapy", "systemic"),
    ("antibody", "systemic"),
    ("targeted therap", "systemic"),
    ("immunotherapy", "systemic"),
    ("bone-strengthening", "systemic"),
    ("systemic therapy", "systemic"),
    ("clinical trials", "pearls"),
    ("side effects", "pearls"),
    ("late effects", "pearls"),
    ("survivorship", "pearls"),
    ("supportive care", "pearls"),
    ("flat closure", "surgical"),
    ("breast reconstruction", "surgical"),
    ("what to consider", "surgical"),
    ("disease progression", "treatment_topic"),
    ("living with", "treatment_topic"),
    ("what's next", "treatment_topic"),
    ("what’s next", "treatment_topic"),
    ("treatment response", "treatment_topic"),
]


def classify_subheading(subheading: str, chapter_default: str) -> str:
    lower = subheading.lower()
    for phrase, bucket in KEYWORD_RULES:
        if phrase in lower:
            return bucket
    return chapter_default


@dataclass
class Chapter:
    title: str
    start_idx: int  # first body page (index), inclusive
    end_idx: int  # last body page (index), inclusive
    default_bucket: str
    subheadings: list[str] = field(default_factory=list)
    # Overrides doc.stage_group for this chapter. Needed when a chapter covers
    # curative-intent / surgical-sequencing content that a stage_group="any"
    # tag would incorrectly surface for metastatic (stage IV) patients --
    # e.g. the invasive-breast guide's "Your treatment options" chapter is
    # about surgery-first sequencing, which doesn't apply to stage IV disease
    # (that has its own dedicated metastatic guide/PDF).
    stage_groups_override: list[str] | None = None


@dataclass
class DocConfig:
    file: str
    doc_key: str
    guideline_name: str
    histology: str
    stage_group: str
    chapters: list[Chapter]


DOCS: list[DocConfig] = [
    DocConfig(
        file="stage_0_breast-patient.pdf",
        doc_key="dcis",
        guideline_name="NCCN Guidelines for Patients: Ductal Carcinoma In Situ (2026)",
        histology="ductal_carcinoma_in_situ",
        stage_group="0",
        chapters=[
            Chapter("About DCIS", 6, 7, "diag",
                    ["What are the parts of the breast?", "How is DCIS treated?", "How can I get the best care?"]),
            Chapter("Testing for DCIS", 9, 14, "diag",
                    ["General health tests", "Imaging tests", "Biopsy", "Estrogen receptor status",
                     "Genetic cancer risk testing", "Key points", "Questions to ask"]),
            Chapter("Types of treatment", 16, 26, "treatment_topic",
                    ["Your care team", "Treatment overview", "Lumpectomy and partial mastectomy", "Mastectomy",
                     "Sentinel lymph node biopsy", "Radiation therapy", "Endocrine therapy", "Clinical trials",
                     "Supportive care", "Side effects", "Survivorship", "Key points", "Questions to ask"]),
            Chapter("Surgery options", 28, 32, "surgical",
                    ["Overview", "Lumpectomy and partial mastectomy options", "Mastectomy option",
                     "Endocrine therapy after lumpectomy", "Follow-up care", "Key points", "Questions to ask"]),
            Chapter("The breast after surgery", 34, 38, "surgical",
                    ["After a lumpectomy or partial mastectomy", "Flat closure after a mastectomy",
                     "Breast reconstruction after a mastectomy", "What to consider", "Key points",
                     "Questions to ask"]),
        ],
    ),
    DocConfig(
        file="breast-invasive-patient.pdf",
        doc_key="invasive",
        guideline_name="NCCN Guidelines for Patients: Invasive Breast Cancer (2026)",
        histology="any",
        stage_group="any",
        chapters=[
            Chapter("About invasive breast cancer", 6, 8, "diag", ["How can I get the best care?"]),
            Chapter("Testing for invasive breast cancer", 10, 21, "diag",
                    ["General health tests", "Imaging tests", "Biopsy", "Estrogen receptor status", "HER2 status",
                     "Genetic cancer risk testing", "Key points", "Questions to ask"]),
            Chapter("Breast cancer staging", 23, 27, "diag",
                    ["How is breast cancer staged?", "TNM scores", "Breast cancer stages", "Key points",
                     "Questions to ask"]),
            Chapter("Types of treatment", 29, 43, "treatment_topic",
                    ["Your care team", "Treatment overview", "Breast surgery", "Lymph node surgery",
                     "Radiation therapy", "Systemic therapy", "Chemotherapy", "Antibody drug conjugates",
                     "HER2-targeted therapy", "Other targeted therapies", "Immunotherapy", "Endocrine therapy",
                     "Bone-strengthening therapy", "Clinical trials", "Key points", "Questions to ask"],
                    stage_groups_override=["I", "II", "III"]),
            Chapter("Supportive care", 45, 49, "pearls",
                    ["What is supportive care?", "Side effects", "Late effects", "Survivorship", "Key points",
                     "Questions to ask"]),
            Chapter("Your treatment options", 51, 61, "treatment_topic",
                    ["Surgery first", "Systemic therapy before surgery", "Systemic therapy after surgery",
                     "What's next?", "Follow-up care", "Key points", "Questions to ask"],
                    stage_groups_override=["I", "II", "III"]),
            Chapter("The breast after surgery", 63, 66, "surgical",
                    ["After a lumpectomy or partial mastectomy", "Flat closure after a mastectomy",
                     "Breast reconstruction after a mastectomy", "What to consider", "Key points",
                     "Questions to ask"],
                    stage_groups_override=["I", "II", "III"]),
            Chapter("Recurrence", 68, 70, "pearls", ["Overview", "Tests", "Treatment", "Key points",
                                                      "Questions to ask"]),
        ],
    ),
    DocConfig(
        file="inflammatory-breast-patient.pdf",
        doc_key="inflammatory",
        guideline_name="NCCN Guidelines for Patients: Inflammatory Breast Cancer (2026)",
        histology="inflammatory",
        stage_group="any",
        chapters=[
            Chapter("About inflammatory breast cancer", 6, 8, "diag", ["How can I get the best care?"]),
            Chapter("Testing for inflammatory breast cancer", 10, 21, "diag",
                    ["General health tests", "Imaging tests", "Biopsy", "Estrogen receptor status", "HER2 status",
                     "Genetic cancer risk testing", "Key points", "Questions to ask"]),
            Chapter("Breast cancer staging", 23, 27, "diag",
                    ["How is breast cancer staged?", "TNM scores", "Breast cancer stages", "Key points",
                     "Questions to ask"]),
            Chapter("Types of treatment", 29, 41, "treatment_topic",
                    ["Your care team", "Treatment overview", "Mastectomy", "Axillary lymph node dissection",
                     "Radiation therapy", "Systemic therapy", "Chemotherapy", "Antibody drug conjugates",
                     "HER2-targeted therapy", "Other targeted therapies", "Immunotherapy", "Endocrine therapy",
                     "Bone-strengthening therapy", "Clinical trials", "Key points", "Questions to ask"],
                    stage_groups_override=["I", "II", "III"]),
            Chapter("Supportive care", 43, 47, "pearls",
                    ["What is supportive care?", "Side effects", "Late effects", "Survivorship", "Key points",
                     "Questions to ask"]),
            Chapter("Treatment before and after surgery", 49, 56, "treatment_topic",
                    ["How is inflammatory breast cancer treated?", "Where does treatment start?",
                     "HER2- breast cancer treatment", "HER2+ breast cancer treatment", "Treatment response",
                     "Follow-up care", "Key points", "Questions to ask"],
                    stage_groups_override=["I", "II", "III"]),
            Chapter("The breast after surgery", 58, 60, "surgical",
                    ["Flat closure after a mastectomy", "Delayed breast reconstruction after a mastectomy",
                     "What to consider", "Key points", "Questions to ask"],
                    stage_groups_override=["I", "II", "III"]),
        ],
    ),
    DocConfig(
        file="stage_iv_breast-patient.pdf",
        doc_key="metastatic",
        guideline_name="NCCN Guidelines for Patients: Metastatic Breast Cancer (2026)",
        histology="any",
        stage_group="IV",
        chapters=[
            Chapter("About metastatic breast cancer", 6, 7, "diag", ["How can I get the best care?"]),
            Chapter("Testing for metastatic breast cancer", 9, 19, "diag",
                    ["General health tests", "Imaging tests", "Biopsy", "Estrogen receptor status", "HER2 status",
                     "Genetic cancer risk testing", "Key points", "Questions to ask"]),
            Chapter("Types of treatment", 21, 31, "treatment_topic",
                    ["Your care team", "Systemic therapy", "Endocrine therapy", "Chemotherapy",
                     "Antibody-drug conjugates", "HER2-targeted therapy", "Other targeted therapies",
                     "Immunotherapy", "Bone-strengthening therapy", "Clinical trials", "Key points",
                     "Questions to ask"]),
            Chapter("Supportive care", 33, 37, "pearls",
                    ["What is supportive care?", "Side effects", "Late effects", "Key points", "Questions to ask"]),
            Chapter("Your treatment options", 39, 46, "treatment_topic",
                    ["HR+ and HER2- metastatic breast cancer", "HR+ and HER2+ metastatic breast cancer",
                     "HR- and HER2+ metastatic breast cancer", "HR- and HER2- metastatic breast cancer",
                     "Monitoring", "Living with metastatic breast cancer", "Disease progression", "Key points",
                     "Questions to ask"]),
        ],
    ),
]


def extract_page_columns(page) -> str:
    """Reconstructs reading order for a 2-column NCCN patient-guide page by
    splitting words into left/right halves and re-lining each half by (top, x0)."""
    mid = page.width * 0.5
    words = page.extract_words(keep_blank_chars=False)
    left = [w for w in words if (w["x0"] + w["x1"]) / 2 < mid]
    right = [w for w in words if (w["x0"] + w["x1"]) / 2 >= mid]

    def lines_from(ws: list[dict]) -> str:
        lines: dict[int, list[dict]] = {}
        for w in ws:
            key = round(w["top"] / 3)
            lines.setdefault(key, []).append(w)
        out = []
        for k in sorted(lines):
            row = sorted(lines[k], key=lambda w: w["x0"])
            out.append(" ".join(x["text"] for x in row))
        return "\n".join(out)

    return lines_from(left) + "\n" + lines_from(right)


def clean_lines(text: str) -> str:
    kept = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if any(p.match(stripped) for p in FOOTER_PATTERNS):
            continue
        kept.append(stripped)
    return "\n".join(kept)


def split_into_segments(chapter_text: str, subheadings: list[str]) -> list[tuple[str, str]]:
    """Anchors on each known subheading string (in order) and returns
    [(subheading_or_'Overview', segment_text), ...]. Subheadings not found
    verbatim (reflow/typography drift) are skipped -- their content stays
    folded into the previous segment."""
    anchors: list[tuple[int, int, str]] = []  # (start, end, label)
    search_from = 0
    for heading in subheadings:
        pattern = re.escape(heading.rstrip("?")).replace(r"\ ", r"\s+")
        m = re.search(pattern, chapter_text[search_from:], re.IGNORECASE)
        if not m:
            continue
        start = search_from + m.start()
        anchors.append((start, search_from + m.end(), heading))
        search_from = search_from + m.end()

    segments: list[tuple[str, str]] = []
    if not anchors:
        return [("Overview", chapter_text)]

    if anchors[0][0] > 0:
        segments.append(("Overview", chapter_text[: anchors[0][0]]))

    for i, (_, end, label) in enumerate(anchors):
        seg_end = anchors[i + 1][0] if i + 1 < len(anchors) else len(chapter_text)
        segments.append((label, chapter_text[end:seg_end]))

    return segments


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


def build_chunks_for_doc(pdf: "pdfplumber.PDF", doc: DocConfig, guideline_version: str) -> list[dict]:
    records: list[dict] = []
    for chapter in doc.chapters:
        pages_text = [extract_page_columns(pdf.pages[i]) for i in range(chapter.start_idx, chapter.end_idx + 1)]
        chapter_text = clean_lines("\n".join(pages_text))
        # Every body page repeats a running header "<chapter-number> <Chapter Title>"
        # above the 2-column region; column reconstruction sometimes merges it into
        # the first body line instead of isolating it on its own line, so a plain
        # per-line footer strip (clean_lines) misses it. Strip it wherever it occurs.
        running_header = re.compile(r"\d{1,2}\s+" + re.escape(chapter.title) + r"\b", re.IGNORECASE)
        chapter_text = running_header.sub("", chapter_text)
        stage_groups = chapter.stage_groups_override or [doc.stage_group]

        for seg_idx, (label, seg_text) in enumerate(split_into_segments(chapter_text, chapter.subheadings)):
            bucket_name = chapter.default_bucket if label == "Overview" else classify_subheading(
                label, chapter.default_bucket
            )
            if bucket_name == "skip":
                continue
            outputs = BUCKETS[bucket_name]
            if not outputs:
                continue

            pieces = chunk_text(seg_text)
            for piece_idx, piece in enumerate(pieces):
                for out_idx, (section_type, topic, biomarker) in enumerate(outputs):
                    for stage_group in stage_groups:
                        chunk_id = (
                            f"nccn-{doc.doc_key}-{chapter.title[:3].lower()}-{seg_idx:02d}-"
                            f"{piece_idx:02d}-{out_idx}-{stage_group.lower()}"
                        )
                        records.append(
                            {
                                "chunk_id": chunk_id,
                                "cancer_type": "breast",
                                "guideline_name": doc.guideline_name,
                                "guideline_version": guideline_version,
                                "section": f"{chapter.title} -- {label}",
                                "section_type": section_type,
                                "evidence_category": "n/a",
                                "histology": doc.histology,
                                "stage_group": stage_group,
                                "line_of_therapy": "any",
                                "biomarker": biomarker,
                                "topic": topic,
                                "region": "global",
                                "text": piece,
                            }
                        )
    return records


def main() -> None:
    settings = get_settings()
    guideline_version = CANCER_TYPES["breast"].guideline_version
    all_chunks: list[dict] = []

    for doc in DOCS:
        path = PDF_DIR / doc.file
        with pdfplumber.open(path) as pdf:
            doc_chunks = build_chunks_for_doc(pdf, doc, guideline_version)
        print(f"{doc.file}: {len(doc_chunks)} chunks")
        all_chunks.extend(doc_chunks)

    output = {
        "guideline_name": "NCCN Guidelines for Patients: Breast Cancer (2026)",
        "guideline_version": guideline_version,
        "cancer_type": "breast",
        "source_note": (
            "Real content extracted from the NCCN Guidelines for Patients PDFs in "
            "data/breast_cancer.pdf/ (DCIS, Invasive, Inflammatory, Metastatic). This is "
            "copyrighted NCCN patient-guide material, not public-domain NCI PDQ text -- "
            "ingested for local/personal project use only, per explicit user decision. "
            "Chunks never assign category_1_preferred/category_2a_alternatives; that "
            "evidence grading isn't stated in patient-guide prose and stays sourced from "
            "the hand-curated PDQ corpus."
        ),
        "chunks": all_chunks,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    print(f"Wrote {len(all_chunks)} chunks to {OUT_JSON}")

    ids = [c["chunk_id"] for c in all_chunks]
    if len(ids) != len(set(ids)):
        dupes = {i for i in ids if ids.count(i) > 1}
        raise RuntimeError(f"Duplicate chunk_ids generated: {dupes}")

    documents = [c["text"] for c in all_chunks]
    metadatas = [
        {k: v for k, v in c.items() if k not in ("chunk_id", "text")}
        for c in all_chunks
    ]

    collection = get_collection()

    # Re-running this script must not leave orphaned ids behind if the chunking
    # scheme changes between runs (e.g. a chapter's stage_groups_override
    # changing the id count) -- clear the "nccn-" namespace first each time.
    existing_ids = collection.get(include=[])["ids"]
    stale_ids = [i for i in existing_ids if i.startswith("nccn-")]
    if stale_ids:
        collection.delete(ids=stale_ids)

    collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
    print(f"Ingested {len(ids)} NCCN patient-guide chunks.")
    print(f"Collection '{settings.chroma_collection}' now has {collection.count()} total chunks.")


if __name__ == "__main__":
    main()
