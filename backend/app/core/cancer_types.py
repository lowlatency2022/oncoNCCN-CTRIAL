"""Registry of supported cancer types (spec extension beyond the original
breast-only build). Single source of truth for anywhere the app previously
hardcoded "breast" / "breast cancer": profile validation, per-cancer vocab
loading, retrieval query text + metadata filtering, and clinical-trial
condition search.

Adding a 12th cancer type is a data change here (plus a vocab file and a
corpus JSON) -- no other module should hardcode a cancer name or list of
cancer types.
"""
from pydantic import BaseModel


class CancerType(BaseModel):
    key: str
    label: str  # frontend selector display, e.g. "Non-Small Cell Lung Cancer (NSCLC)"
    display_name: str  # lowercase, used in retrieval query text + trial condition search, e.g. "non-small cell lung cancer"
    guideline_version: str  # pinned corpus version for this cancer type (REQ-F-8, REQ-NF-6)


_CANCER_TYPES_LIST: list[CancerType] = [
    CancerType(
        key="breast",
        label="Breast Cancer",
        display_name="breast cancer",
        guideline_version="NCI-PDQ-Breast-2026-07",
    ),
    CancerType(
        key="nsclc",
        label="Non-Small Cell Lung Cancer (NSCLC)",
        display_name="non-small cell lung cancer",
        guideline_version="NCI-PDQ-NSCLC-2026-07",
    ),
    CancerType(
        key="colorectal",
        label="Colorectal Cancer",
        display_name="colorectal cancer",
        guideline_version="NCI-PDQ-Colorectal-2026-07",
    ),
    CancerType(
        key="prostate",
        label="Prostate Cancer",
        display_name="prostate cancer",
        guideline_version="NCI-PDQ-Prostate-2026-07",
    ),
    CancerType(
        key="pancreatic",
        label="Pancreatic Cancer",
        display_name="pancreatic cancer",
        guideline_version="NCI-PDQ-Pancreatic-2026-07",
    ),
    CancerType(
        key="melanoma",
        label="Melanoma",
        display_name="melanoma",
        guideline_version="NCI-PDQ-Melanoma-2026-07",
    ),
    CancerType(
        key="ovarian",
        label="Ovarian Cancer",
        display_name="ovarian cancer",
        guideline_version="NCI-PDQ-Ovarian-2026-07",
    ),
    CancerType(
        key="bladder",
        label="Bladder Cancer",
        display_name="bladder cancer",
        guideline_version="NCI-PDQ-Bladder-2026-07",
    ),
    CancerType(
        key="renal_cell",
        label="Renal Cell Carcinoma (Kidney)",
        display_name="renal cell carcinoma",
        guideline_version="NCI-PDQ-RenalCell-2026-07",
    ),
    CancerType(
        key="cervical",
        label="Cervical Cancer",
        display_name="cervical cancer",
        guideline_version="NCI-PDQ-Cervical-2026-07",
    ),
    CancerType(
        key="endometrial",
        label="Endometrial (Uterine) Cancer",
        display_name="endometrial cancer",
        guideline_version="NCI-PDQ-Endometrial-2026-07",
    ),
]

CANCER_TYPES: dict[str, CancerType] = {ct.key: ct for ct in _CANCER_TYPES_LIST}


def list_cancer_types() -> list[CancerType]:
    return list(_CANCER_TYPES_LIST)
