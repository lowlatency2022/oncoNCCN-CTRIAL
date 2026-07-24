"""Thin wrapper around a local persistent ChromaDB client/collection.

Uses Chroma's bundled default embedding function (no external API key
needed) so retrieval works standalone from generation. Swapping the mock
corpus for a real licensed one later is just re-running the ingest script
against a new collection/version -- this module does not change.
"""
from functools import lru_cache

import chromadb
from chromadb.api.models.Collection import Collection

from app.core.config import get_settings


@lru_cache
def get_client() -> chromadb.ClientAPI:
    settings = get_settings()
    settings.chroma_dir.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(settings.chroma_dir))


@lru_cache
def get_collection() -> Collection:
    settings = get_settings()
    return get_client().get_or_create_collection(name=settings.chroma_collection)
