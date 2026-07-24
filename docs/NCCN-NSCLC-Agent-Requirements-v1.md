# Requirements Specification — NCCN NSCLC Decision-Support Agent (Standalone v1)

| | |
|---|---|
| **Document** | Software Requirements Specification (SRS) |
| **Product** | NCCN-grounded oncology decision-support agent — Non-Small Cell Lung Cancer (NSCLC) |
| **Release** | v1 — Standalone (no EHR integration) |
| **Status** | Draft for client review |
| **Owner** | *[Your name / vendor]* |
| **Prepared for** | *[Client name]* |
| **Date** | *[To be filled]* |

> **Note on this draft.** Regulatory classification and NCCN licensing terms are stated here as *requirements and dependencies*, not as legal conclusions. Both must be confirmed by qualified counsel / a regulatory consultant and by NCCN's licensing team before build begins. See §5 and §10.

---

## 1. Purpose

This document specifies the requirements for **v1** of an NCCN-grounded decision-support agent covering **NSCLC only**, deployed as a **standalone** application (data entered manually, no EHR connection). It defines scope, functional and non-functional requirements, the shared patient-profile contract, the NCCN knowledge-base requirements, regulatory/licensing constraints, and acceptance criteria.

It is written so that a later **Clinical Trial Matching agent** can reuse the same patient profile without rework (see §12).

---

## 2. Product overview

A single NCCN-grounded retrieval engine that produces cited output in **two modes** from the same patient profile and the same retrieved guideline content:

- **Clinician mode** — a technical, ranked, section-cited treatment card for a qualified clinician.
- **Patient mode** — a plain-language explanation of the diagnosis and treatment *approaches*, plus personalized questions to ask the care team. **Non-prescriptive** (does not rank or assign a regimen to the individual).

```
Input form → Patient Profile (shared contract) → NCCN retrieval (ChromaDB) → Generation (mode-specific) → Cited output
```

The core principle governing the entire design: **the tool surfaces and organizes NCCN guideline content with citations; it does not act as the decision-maker.** A clinician is always the decision-maker.

---

## 3. Scope

### 3.1 In scope (v1)
- Single cancer type: **NSCLC** (small-cell lung cancer explicitly excluded from v1).
- Standalone web application; manual data entry.
- Two output modes: clinician and patient.
- NCCN-grounded retrieval with per-chunk citation to guideline version + section.
- Guideline **version control** and audit logging.

### 3.2 Out of scope (v1) — see §12 for roadmap
- EHR / FHIR integration.
- SCLC and all non-lung cancers.
- Clinical Trial Matching agent (design accommodates it; not built in v1).
- Direct-to-patient public release (patient mode is validated internally / clinician-mediated first).
- Any autonomous action (ordering, prescribing, scheduling).

---

## 4. Users & stakeholders

| User | Mode | Primary need | v1 priority |
|---|---|---|---|
| Oncologist / clinician | Clinician | Fast, cited, guideline-grounded card for one patient | **Primary** |
| Internal medical / research team | Clinician | Reference, validation, QA | **Primary** |
| Patient / caregiver | Patient | Understand diagnosis; questions for their doctor | Secondary (internal/mediated first) |

> **Sequencing requirement (REQ-USR-1):** Patient mode ships to real patients only *after* clinical validation (§11) and legal review. In early v1 it is used internally or clinician-mediated.

---

## 5. Assumptions & dependencies (critical — build-blocking)

| ID | Dependency | Why it blocks | Owner |
|---|---|---|---|
| DEP-1 | **NCCN content license** confirmed, terms read | Ingesting NCCN PDFs into a commercial product without a license is prohibited; license terms constrain storage & display | Client + NCCN |
| DEP-2 | **Two corpora** clarified: clinician NCCN Guidelines + NCCN Guidelines for Patients (licensed separately) | Patient mode should be grounded in patient-licensed content | Client + NCCN |
| DEP-3 | **Regulatory classification** confirmed (target: non-device clinical decision support) | Determines design constraints and legal exposure | Regulatory consultant |
| DEP-4 | **Cloud + BAAs** (cloud provider + LLM provider) if any PHI is processed | HIPAA / data-protection compliance | Client + vendor |
| DEP-5 | LLM provider access (e.g., Anthropic API with BAA) | Generation layer | Vendor |

> **Parallelization strategy (to avoid DEP-1 blocking all work):** build the pipeline (form → profile → retrieval → generation) against a **small, internally-authored mock NSCLC dataset**, then swap in the licensed corpus once DEP-1/DEP-2 close. No licensed content is used until then.

---

## 6. Functional requirements

### 6.1 Input & patient profile
- **REQ-F-1** The system shall present an input form capturing the NSCLC clinical profile (§9).
- **REQ-F-2** The system shall produce a normalized, agent-agnostic **patient profile** object (§8) from the form.
- **REQ-F-3** Clinician-mode input shall require: histology, stage, biomarkers, line of therapy, ECOG.
- **REQ-F-4** Patient-mode input shall be **tolerant of missing/uncertain fields** and remain useful with partial data (e.g., "lung cancer, stage IV" only), while clearly indicating what additional information (e.g., biomarker results) would enable a fuller explanation.
- **REQ-F-5** The system shall validate inputs against controlled vocabularies (histology types, stage groups, known NSCLC biomarkers) and flag unrecognized values.

### 6.2 Retrieval
- **REQ-F-6** The system shall construct a retrieval query from the patient profile.
- **REQ-F-7** The system shall retrieve NCCN chunks from ChromaDB using **metadata filters** (cancer type, histology, stage, line of therapy, biomarker, section type, evidence category) combined with semantic search.
- **REQ-F-8** Retrieval shall be scoped to a **single, pinned guideline version** per request; the version shall be recorded.
- **REQ-F-9** Every retrieved chunk shall carry its source reference (guideline name, version, section/page).

### 6.3 Generation — clinician mode
- **REQ-F-10** Clinician mode shall generate a card with sections: *Category 1 Preferred Regimens; Category 2A Alternatives; Radiation; Surgical Recommendation; Biomarker-Guided Therapy; Follow-up & Surveillance; NCCN Clinical Pearls.*
- **REQ-F-11** Every clinical statement shall be **cited** to a specific retrieved NCCN section/version.
- **REQ-F-12** Where regimen dose/schedule/cycle appears in source, it shall be preserved verbatim within licensing limits.
- **REQ-F-13** If content for a section is not in the retrieved context, the system shall output *"Not specified in retrieved NCCN context"* rather than infer.
- **REQ-F-14** The output shall report **how many chunks/sections** grounded the response (grounding transparency).

### 6.4 Generation — patient mode
- **REQ-F-15** Patient mode shall explain the diagnosis, biomarkers, and treatment *approaches* in plain language.
- **REQ-F-16** Patient mode shall generate **personalized questions to ask the care team**.
- **REQ-F-17** Patient mode shall **not** rank regimens or state a specific treatment as "your treatment."
- **REQ-F-18** Every patient-mode output shall direct the user back to their care team and carry a clear "educational, not medical advice" disclaimer.

### 6.5 Guardrails (both modes)
- **REQ-F-19** The system shall not output clinical content that is not grounded in retrieved NCCN context (no hallucinated regimens).
- **REQ-F-20** The system shall not present output in its own authoritative voice as a directive to a specific patient (regulatory posture, §10).
- **REQ-F-21** Outputs shall be reproducible/traceable: the exact inputs, retrieved chunks, guideline version, and prompt shall be logged (§10.2).

---

## 7. Non-functional requirements

| ID | Requirement |
|---|---|
| REQ-NF-1 | **Latency:** clinician card returned within a target of ~10–20s (tunable); show progress state. |
| REQ-NF-2 | **Accuracy/grounding:** measured against a validation set (§11); target defined with clinical reviewers. |
| REQ-NF-3 | **Availability:** standard production SLA for the client's cloud (e.g., 99.5%). |
| REQ-NF-4 | **Auditability:** 100% of generations logged with inputs, retrieved sources, version, output. |
| REQ-NF-5 | **Security:** encryption in transit and at rest; role-based access; least-privilege. |
| REQ-NF-6 | **Version control:** guideline updates are versioned; prior versions retained for audit reproducibility. |
| REQ-NF-7 | **Maintainability:** new guideline versions ingestable without code changes to the agent core. |
| REQ-NF-8 | **Scalability:** additional cancer types added as new collections without re-architecture. |

---

## 8. Shared patient profile contract (agent-agnostic)

> **This is the most important design object in the system.** It is defined as a neutral clinical fact object that *any* downstream agent (NCCN now, Trial matcher later) can consume. It must **not** embed NCCN-specific or trial-specific assumptions.

Illustrative structure (final schema to be produced as a separate artifact):

```json
{
  "profile_id": "string",
  "demographics": { "age": 0, "sex": "string" },
  "performance_status": { "ecog": 0 },
  "diagnosis": {
    "cancer_type": "NSCLC",
    "histology": "adenocarcinoma | squamous | ...",
    "stage_group": "I | II | III | IV",
    "tnm": "optional",
    "disease_setting": "newly_diagnosed | adjuvant | neoadjuvant | metastatic | recurrent"
  },
  "biomarkers": [
    { "name": "EGFR", "status": "positive|negative|unknown", "detail": "optional" },
    { "name": "PD-L1", "status": "value", "detail": "TPS %" }
  ],
  "prior_treatment": {
    "line_of_therapy": "1L | 2L | 3L+",
    "surgery": "bool/desc",
    "radiation": "bool/desc",
    "systemic_therapy": []
  },
  "clinical_status": { "metastatic_sites": [], "resectable": "bool|unknown", "symptoms": [] },
  "data_completeness": "complete | partial"
}
```

- **REQ-PROF-1** The profile shall be consumable without reference to which agent will use it.
- **REQ-PROF-2** The profile shall carry a `data_completeness` signal so agents can adapt (esp. patient mode).
- **REQ-PROF-3** In v1 the profile is populated by the input form; the schema shall allow an alternate populator (EHR/FHIR) later without change to consumers.

---

## 9. NSCLC clinical input fields (v1)

**Required (clinician mode):**
- Histology — squamous vs. non-squamous *(gates drug eligibility; non-negotiable for lung)*
- Stage group (I–IV) and disease setting
- Biomarkers — NSCLC actionable set: **EGFR, ALK, ROS1, BRAF, KRAS G12C, MET exon 14, RET, NTRK, HER2, PD-L1 (%)** *(list correct as of early 2026 — verify against the licensed guideline version, as the actionable set grows over time)*
- Line of therapy (1L / 2L+)
- ECOG performance status

**Optional (v1) — nuance, not correctness:** TNM detail, metastatic sites, prior-treatment detail, comorbidities/organ function, resectability flag, biomarker test method/values beyond PD-L1 %.

---

## 10. Regulatory, licensing & compliance requirements

### 10.1 Regulatory posture
- **REQ-REG-1** The product shall be designed to remain within **non-device clinical decision support**: it displays guideline content with citations for independent clinician review, and does not function as the decision-maker.
- **REQ-REG-2** Design shall avoid "the system recommends treatment X for *this specific patient*" phrasing that could reclassify it as a regulated medical device. *(Classification to be confirmed per DEP-3, per target market.)*
- **REQ-REG-3** Patient mode shall carry educational-use disclaimers and always defer to the care team (§6.4).

### 10.2 Licensing
- **REQ-LIC-1** No NCCN content shall be ingested, stored, or displayed until the license (DEP-1/DEP-2) is confirmed and its storage/display/attribution terms are implemented.
- **REQ-LIC-2** The system shall honor NCCN attribution and display terms (verbatim-vs-paraphrase, footnotes, version display) as specified by the license.

### 10.3 Data protection
- **REQ-DP-1** Where feasible, PHI shall not leave the client boundary; the LLM shall receive a **de-identified clinical summary** (histology, stage, biomarkers, ECOG), not identifiers.
- **REQ-DP-2** BAAs shall be in place with cloud and LLM providers before any PHI processing (DEP-4).
- **REQ-DP-3** Full audit log of every generation (inputs, retrieved sources, version, output, timestamp, user) retained per policy.

---

## 11. Validation & acceptance criteria

> The step that separates a demo from a production clinical system. Often as large as the build itself.

- **REQ-VAL-1** A validation set of representative NSCLC cases shall be assembled with expected guideline-grounded content, reviewed by a qualified oncologist.
- **REQ-VAL-2** Clinician-mode outputs shall be reviewed against this set; acceptance thresholds for grounding accuracy and absence of hallucination defined with clinical reviewers **before** release.
- **REQ-VAL-3** Patient-mode outputs shall be reviewed for accuracy, readability, and — critically — **absence of prescriptive language**.
- **REQ-VAL-4** A human-in-the-loop sign-off step shall exist for clinical use.
- **REQ-VAL-5** No release to real patients until REQ-VAL-1–4 pass and legal review completes.

**v1 acceptance = all "Required" functional requirements met + validation thresholds passed on the NSCLC validation set + licensing and regulatory sign-off obtained.**

---

## 12. Future roadmap (design-for, don't build in v1)

| Phase | Addition | Reuses |
|---|---|---|
| v1 | NCCN NSCLC, standalone, 2 modes | — |
| v1.x | SCLC + additional cancers | Same engine, new collections |
| v2 | **Clinical Trial Matching agent** | **Same shared patient profile (§8)** |
| v2.x | EHR / FHIR integration | Same profile, new populator (§8, REQ-PROF-3) |

The shared patient profile (§8) is the integration seam that makes each addition "plug in a consumer" rather than "rewrite."

---

## 13. Key risks

| Risk | Impact | Mitigation |
|---|---|---|
| NCCN license delayed/denied | Blocks real content | Build on mock data in parallel (§5); escalate license now |
| Regulatory misclassification | Legal exposure / redesign | Confirm posture early (DEP-3); design non-device from day 1 |
| Hallucinated clinical content | Patient safety | Grounding guardrails (§6.5), citation, validation (§11) |
| Patient mode drifts prescriptive | Safety + regulatory | Hard separation of modes (REQ-F-17), validation (REQ-VAL-3) |
| Guideline version drift | Stale recommendations | Version control (REQ-NF-6), pinned-version retrieval |
| PHI exposure | Compliance breach | De-identified summary to LLM (REQ-DP-1), BAAs |

---

## 14. Proposed build order (v1)

1. **Patient profile schema** (§8) — the foundation every piece touches.
2. **Input form** — produces the profile; clinician + forgiving patient variant.
3. **Generation, two modes** — against mock NCCN data, to prove the pipeline end-to-end.
4. **Real retrieval** — ingest, chunk, tag, and load the **licensed** NCCN corpus once DEP-1/DEP-2 close; swap out mock.
5. **Validation & audit** — build the validation set, logging, and sign-off flow.

---

## 15. Open items for client

1. Confirm NCCN license + which corpora (clinician + patient).
2. Engage regulatory consultant for classification in target market(s).
3. Confirm cloud + BAAs.
4. Confirm v1 user priority (recommend: clinician/internal first, patient mode internal/mediated).
5. Identify the oncologist reviewer(s) for validation (§11).

---

*End of specification. This is a draft for review; regulatory and licensing statements require confirmation by qualified counsel and NCCN before build begins.*
