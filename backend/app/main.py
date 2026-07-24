"""FastAPI application entrypoint.

Run from backend/: `uvicorn app.main:app --reload`
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import cancer_types, generate, health, trials, vocab
from app.core.config import get_settings
from app.core.logging import configure_logging

configure_logging()

app = FastAPI(
    title="NCCN Decision-Support Agent",
    description=(
        "Retrieves guideline content (NCI PDQ + NCCN patient guides) across 11 supported cancer "
        "types and generates cited output in clinician or patient mode. See "
        "docs/NCCN-NSCLC-Agent-Requirements-v1.md."
    ),
    version="1.0.0",
)

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix="/api")
app.include_router(cancer_types.router, prefix="/api")
app.include_router(vocab.router, prefix="/api")
app.include_router(generate.router, prefix="/api")
app.include_router(trials.router, prefix="/api")
