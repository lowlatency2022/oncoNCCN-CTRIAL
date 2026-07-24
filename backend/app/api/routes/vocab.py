"""GET /api/vocab -- controlled vocabularies for the frontend form (REQ-F-5),
scoped to a cancer type since histology/biomarkers differ per cancer type."""
from fastapi import APIRouter, HTTPException, Query

from app.models.vocab import VocabResponse
from app.services.profile_builder import get_vocab
from app.utils.errors import ProfileValidationError

router = APIRouter()


@router.get("/vocab", response_model=VocabResponse)
def vocab(cancer_type: str = Query(...)) -> VocabResponse:
    try:
        return get_vocab(cancer_type)
    except ProfileValidationError as exc:
        raise HTTPException(status_code=422, detail={"missing_fields": exc.missing_fields}) from exc
