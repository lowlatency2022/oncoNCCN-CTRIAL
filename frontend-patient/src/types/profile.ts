// Mirrors backend/app/models/{patient_profile,output,vocab}.py.
// Kept as one file since both sides of the request/response pair are small
// and always change together.

export type BiomarkerStatus = "positive" | "negative" | "unknown";

/** "india" adds ICMR consensus-document content on top of the default global
 * corpus (NCI PDQ + NCCN patient guides) -- see backend query_builder.py. */
export type GuidelineRegion = "global" | "india";

export interface BiomarkerInput {
  name: string;
  status: BiomarkerStatus;
  detail?: string | null;
}

/** What the form submits. Same shape for both modes -- REQ-F-3/F-4 are
 * enforced server-side by profile_builder, not by this type. */
export interface RawFormInput {
  age?: number | null;
  sex?: string | null;
  location?: string | null;
  radius_miles?: number | null;
  ecog?: number | null;
  region?: GuidelineRegion;
  cancer_type?: string | null;
  histology?: string | null;
  stage_group?: string | null;
  disease_setting?: string | null;
  tnm?: string | null;
  line_of_therapy?: string | null;
  biomarkers: BiomarkerInput[];
  metastatic_sites: string[];
  resectable?: boolean | null;
  symptoms: string[];
  prior_surgery?: boolean | null;
  prior_radiation?: boolean | null;
  prior_systemic_therapy: string[];
}

export interface VocabResponse {
  histology: string[];
  stage_groups: string[];
  biomarkers: string[];
  lines_of_therapy: string[];
  disease_settings: string[];
}

export interface CancerTypeInfo {
  key: string;
  label: string;
}

export interface PatientProfile {
  profile_id: string;
  region: GuidelineRegion;
  demographics: { age: number | null; sex: string | null; location: string | null };
  performance_status: { ecog: number | null };
  diagnosis: {
    cancer_type: string;
    histology: string | null;
    stage_group: string | null;
    tnm: string | null;
    disease_setting: string | null;
  };
  biomarkers: { name: string; status: BiomarkerStatus; detail: string | null }[];
  prior_treatment: {
    line_of_therapy: string | null;
    surgery: boolean | null;
    radiation: boolean | null;
    systemic_therapy: string[];
  };
  clinical_status: {
    metastatic_sites: string[];
    resectable: boolean | null;
    symptoms: string[];
  };
  data_completeness: "complete" | "partial";
  validation_warnings: string[];
}

export interface Citation {
  guideline_name: string;
  guideline_version: string;
  section: string;
  section_type: string;
}

export interface CardSection {
  key: string;
  title: string;
  content: string;
  citations: Citation[];
  grounded: boolean;
}

export interface GroundingMeta {
  total_chunks_used: number;
  guideline_version: string;
  audit_id: string;
}

export interface ClinicianCardResponse {
  mode: "clinician";
  profile: PatientProfile;
  sections: CardSection[];
  grounding: GroundingMeta;
  guardrail_flags: string[];
}

export interface TreatmentApproach {
  summary: string;
  citations: Citation[];
}

export interface PatientExplanationResponse {
  mode: "patient";
  profile: PatientProfile;
  diagnosis_explanation: string;
  biomarker_explanation: string;
  treatment_approaches: TreatmentApproach[];
  questions_for_care_team: string[];
  disclaimer: string;
  data_completeness_note: string | null;
  grounding: GroundingMeta;
  guardrail_flags: string[];
}

export interface ValidationErrorDetail {
  missing_fields: string[];
}

export interface TrialLocation {
  facility: string | null;
  city: string | null;
  state: string | null;
  country: string | null;
}

export interface TrialMatch {
  nct_id: string;
  title: string;
  status: string;
  brief_summary: string | null;
  eligibility_criteria: string | null;
  url: string;
  locations: TrialLocation[];
  score: number;
  match_reasons: string[];
  exclusion_flags: string[];
}

export interface TrialSearchResponse {
  trials: TrialMatch[];
  query_used: string;
  total_count: number | null;
  location_resolved: boolean;
}
