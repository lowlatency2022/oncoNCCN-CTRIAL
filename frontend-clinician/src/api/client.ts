import type {
  CancerTypeInfo,
  ClinicianCardResponse,
  PatientExplanationResponse,
  RawFormInput,
  TrialSearchResponse,
  ValidationErrorDetail,
  VocabResponse,
} from "../types/profile";

export class ApiError extends Error {
  missingFields?: string[];

  constructor(message: string, missingFields?: string[]) {
    super(message);
    this.missingFields = missingFields;
  }
}

async function postJson<T>(path: string, body: RawFormInput): Promise<T> {
  const response = await fetch(`/api${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

  if (!response.ok) {
    if (response.status === 422) {
      const payload = (await response.json()) as { detail: ValidationErrorDetail };
      throw new ApiError("Missing required fields", payload.detail.missing_fields);
    }
    throw new ApiError(`Request to ${path} failed (${response.status})`);
  }

  return response.json() as Promise<T>;
}

export function getCancerTypes(): Promise<CancerTypeInfo[]> {
  return fetch("/api/cancer-types").then((r) => r.json());
}

export function getVocab(cancerType: string): Promise<VocabResponse> {
  return fetch(`/api/vocab?cancer_type=${encodeURIComponent(cancerType)}`).then((r) => r.json());
}

export function generateClinician(input: RawFormInput): Promise<ClinicianCardResponse> {
  return postJson<ClinicianCardResponse>("/generate/clinician", input);
}

export function generatePatient(input: RawFormInput): Promise<PatientExplanationResponse> {
  return postJson<PatientExplanationResponse>("/generate/patient", input);
}

export function searchTrials(input: RawFormInput): Promise<TrialSearchResponse> {
  return postJson<TrialSearchResponse>("/trials/search", input);
}
