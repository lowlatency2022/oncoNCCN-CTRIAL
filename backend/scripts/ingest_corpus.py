"""Loads every guideline corpus JSON in backend/data/corpus/ into the local
ChromaDB collection with full metadata -- one file per cancer type (e.g.
breast_pdq_v1.json, nsclc_pdq_v1.json, ...), all landing in the same shared
collection, disambiguated by the "cancer_type" metadata field.

The corpus is real NCI PDQ content (U.S. government work, public domain) --
not NCCN text, and not synthetic mock data. Per-chunk "guideline_name" in the
corpus JSON overrides the top-level default, so chunks drawn from a different
real source (e.g. a general NCI treatment-type page) cite that source
correctly instead of being mislabeled. Every corpus file must declare a
top-level "cancer_type" key (must match a key in app.core.cancer_types.CANCER_TYPES);
this is stamped onto every chunk the same way "guideline_name" is.

Usage (from backend/):
    python scripts/ingest_corpus.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.cancer_types import CANCER_TYPES  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.services.retrieval.chroma_client import get_collection  # noqa: E402


def ingest_file(path: Path, collection) -> int:
    with open(path, encoding="utf-8") as f:
        corpus = json.load(f)

    cancer_type = corpus["cancer_type"]
    if cancer_type not in CANCER_TYPES:
        raise ValueError(f"{path.name}: unknown cancer_type '{cancer_type}'")

    default_guideline_name = corpus["guideline_name"]
    guideline_version = corpus["guideline_version"]
    chunks = corpus["chunks"]

    ids, documents, metadatas = [], [], []
    for chunk in chunks:
        ids.append(chunk["chunk_id"])
        documents.append(chunk["text"])
        metadatas.append(
            {
                "cancer_type": chunk.get("cancer_type", cancer_type),
                "guideline_name": chunk.get("guideline_name", default_guideline_name),
                "guideline_version": guideline_version,
                "section": chunk["section"],
                "section_type": chunk["section_type"],
                "evidence_category": chunk.get("evidence_category", "n/a"),
                "histology": chunk.get("histology", "any"),
                "stage_group": chunk.get("stage_group", "any"),
                "line_of_therapy": chunk.get("line_of_therapy", "any"),
                "biomarker": chunk.get("biomarker", "any"),
                "topic": chunk.get("topic", "n/a"),
                # Chunks that predate the "region" field (query_builder._region_clause)
                # default to "global" here so a plain upsert re-run never silently
                # wipes it back out (Chroma's $in requires the field present).
                "region": chunk.get("region", "global"),
            }
        )

    collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
    print(f"  {path.name}: ingested {len(ids)} chunks from '{default_guideline_name}' ({guideline_version})")
    return len(ids)


def main() -> None:
    settings = get_settings()
    collection = get_collection()

    corpus_files = sorted(settings.corpus_dir.glob("*.json"))
    if not corpus_files:
        print(f"No corpus files found in {settings.corpus_dir}")
        return

    total = 0
    for path in corpus_files:
        total += ingest_file(path, collection)

    print(f"Ingested {total} chunks total from {len(corpus_files)} corpus file(s).")
    print(f"Collection '{settings.chroma_collection}' now has {collection.count()} total chunks.")


if __name__ == "__main__":
    main()
