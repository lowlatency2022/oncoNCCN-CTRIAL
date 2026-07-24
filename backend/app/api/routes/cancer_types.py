"""GET /api/cancer-types -- the list of supported cancer types, for the
frontend's cancer-type selector."""
from fastapi import APIRouter

from app.core.cancer_types import list_cancer_types
from app.models.vocab import CancerTypeInfo

router = APIRouter()


@router.get("/cancer-types", response_model=list[CancerTypeInfo])
def cancer_types() -> list[CancerTypeInfo]:
    return [CancerTypeInfo(key=ct.key, label=ct.label) for ct in list_cancer_types()]
