"""Central application settings, loaded from environment / .env."""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- LLM generation ---
    llm_provider: str = "mock"  # "mock" | "openai"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    # --- Retrieval ---
    chroma_dir: Path = BACKEND_ROOT / "data" / "chroma_db"
    # One shared collection across all cancer types, scoped per-query by the
    # "cancer_type" metadata filter (see query_builder._cancer_type_clause).
    chroma_collection: str = "guidelines"
    corpus_dir: Path = BACKEND_ROOT / "data" / "corpus"
    vocab_dir: Path = BACKEND_ROOT / "data" / "vocab"

    # Guideline version is no longer global -- each cancer type pins its own
    # (app.core.cancer_types.CANCER_TYPES[key].guideline_version), since NCI
    # PDQ pages for different cancer types update on different schedules.

    # Number of chunks retrieved per card section / patient-mode topic.
    retrieval_top_k: int = 3

    # --- Audit ---
    audit_log_dir: Path = BACKEND_ROOT / "data" / "audit_log"

    # --- API ---
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ]

    # --- Clinical trial matching ---
    ct_gov_base_url: str = "https://clinicaltrials.gov/api/v2/studies"
    nominatim_base_url: str = "https://nominatim.openstreetmap.org/search"
    nominatim_user_agent: str = "nccn-breast-agent/1.0 (contact: gandatereetik06@gmail.com)"
    trials_default_radius_miles: int = 100
    trials_page_size: int = 10
    trials_candidate_pool_size: int = 30


@lru_cache
def get_settings() -> Settings:
    return Settings()
