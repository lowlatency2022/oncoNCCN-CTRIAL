"""One-time migration: tags every existing chunk that predates the "region"
metadata field (the hand-curated PDQ corpus and the NCCN patient-guide
chunks) as region="global".

Why this matters: query_builder.py filters every query on
{"region": {"$in": [profile.region, "global"]}}. Chroma's $in match requires
the field to be present on the document -- a chunk with no "region" key at
all does NOT match, so without this backfill, adding the region filter would
silently drop every pre-existing chunk out of all results (not just for
India-region queries, for every query, including the default "global" mode).

Safe to re-run: only touches ids that don't already have a region key.

Usage (from backend/):
    python scripts/backfill_region_metadata.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.retrieval.chroma_client import get_collection  # noqa: E402


def main() -> None:
    collection = get_collection()
    existing = collection.get(include=["metadatas"])
    ids, metadatas = existing["ids"], existing["metadatas"]

    update_ids, update_metadatas = [], []
    for chunk_id, meta in zip(ids, metadatas):
        if meta.get("region"):
            continue
        patched = dict(meta)
        patched["region"] = "global"
        update_ids.append(chunk_id)
        update_metadatas.append(patched)

    if update_ids:
        collection.update(ids=update_ids, metadatas=update_metadatas)

    print(f"Backfilled region='global' onto {len(update_ids)} chunk(s) (of {len(ids)} total).")


if __name__ == "__main__":
    main()
