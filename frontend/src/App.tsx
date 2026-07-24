import { useEffect, useState } from "react";
import { ApiError, generateClinician, generatePatient, getVocab, searchTrials } from "./api/client";
import { ClinicalTrials } from "./components/ClinicalTrials/ClinicalTrials";
import { ClinicianCard } from "./components/ClinicianCard/ClinicianCard";
import { InputForm } from "./components/InputForm/InputForm";
import { PatientExplanation } from "./components/PatientExplanation/PatientExplanation";
import type {
  ClinicianCardResponse,
  PatientExplanationResponse,
  RawFormInput,
  TrialSearchResponse,
  VocabResponse,
} from "./types/profile";

type Step = "profile" | "mode" | "results";
type Mode = "clinician" | "patient";
type ResultsView = "nccn" | "trials";
type Result = { mode: "clinician"; data: ClinicianCardResponse } | { mode: "patient"; data: PatientExplanationResponse };

export default function App() {
  const [step, setStep] = useState<Step>("profile");
  const [formInput, setFormInput] = useState<RawFormInput | null>(null);
  const [mode, setMode] = useState<Mode | null>(null);
  const [resultsView, setResultsView] = useState<ResultsView>("nccn");

  const [vocab, setVocab] = useState<VocabResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<Result | null>(null);

  const [trials, setTrials] = useState<TrialSearchResponse | null>(null);
  const [trialsLoading, setTrialsLoading] = useState(false);
  const [trialsError, setTrialsError] = useState<string | null>(null);
  const [attemptedLocation, setAttemptedLocation] = useState<string | null>(null);

  useEffect(() => {
    getVocab()
      .then(setVocab)
      .catch(() => setError("Could not load form options from the backend. Is it running?"));
  }, []);

  function handleProfileSubmit(input: RawFormInput) {
    setFormInput(input);
    setStep("mode");
  }

  function handleModeSelect(chosenMode: Mode) {
    if (!formInput) return;
    setMode(chosenMode);
    setResultsView("nccn");
    setStep("results");
    runGeneration(chosenMode, formInput);
  }

  function runGeneration(chosenMode: Mode, input: RawFormInput) {
    setLoading(true);
    setError(null);
    setResult(null);

    setTrialsLoading(true);
    setTrialsError(null);
    setTrials(null);
    setAttemptedLocation(input.location ?? null);

    const generationPromise: Promise<Result> =
      chosenMode === "clinician"
        ? generateClinician(input).then((data): Result => ({ mode: "clinician", data }))
        : generatePatient(input).then((data): Result => ({ mode: "patient", data }));

    generationPromise
      .then(setResult)
      .catch((err) => {
        if (err instanceof ApiError && err.missingFields) {
          setError(`Missing required fields: ${err.missingFields.join(", ")}`);
        } else {
          setError(err instanceof Error ? err.message : "Something went wrong generating the output.");
        }
      })
      .finally(() => setLoading(false));

    searchTrials(input)
      .then(setTrials)
      .catch((err) => setTrialsError(err instanceof Error ? err.message : "Could not search ClinicalTrials.gov."))
      .finally(() => setTrialsLoading(false));
  }

  function editProfile() {
    setStep("profile");
  }

  function changeMode() {
    setStep("mode");
  }

  return (
    <div className="app-shell">
      <header className="app-header">
        <h1>NCCN Breast Cancer Decision-Support Agent</h1>
        <p className="app-subtitle">
          Standalone v1 &middot; retrieves and cites NCCN-style guideline content &mdash; it does not make the
          treatment decision.
        </p>
      </header>

      <ol className="step-indicator">
        <li className={step === "profile" ? "active" : formInput ? "done" : ""}>1. Patient profile</li>
        <li className={step === "mode" ? "active" : mode ? "done" : ""}>2. Choose mode</li>
        <li className={step === "results" ? "active" : ""}>3. Results</li>
      </ol>

      {step === "profile" && (
        <section className="wizard-panel wizard-panel-narrow">
          <h2>Tell us about the patient</h2>
          <p className="app-subtitle">This information feeds both the NCCN agent and the clinical trials search.</p>
          <InputForm mode="clinician" vocab={vocab} loading={false} submitLabel="Continue" onSubmit={handleProfileSubmit} />
        </section>
      )}

      {step === "mode" && (
        <section className="wizard-panel wizard-panel-narrow mode-select">
          <h2>How should the output be presented?</h2>
          <p className="app-subtitle">Pick clinician mode for a technical, citation-heavy card, or patient mode for a plain-language explanation.</p>
          <div className="mode-select-options">
            <button className="mode-select-card" onClick={() => handleModeSelect("clinician")}>
              <span className="mode-select-title">Clinician mode</span>
              <span className="mode-select-desc">Structured, guideline-cited card for clinical decision support.</span>
            </button>
            <button className="mode-select-card" onClick={() => handleModeSelect("patient")}>
              <span className="mode-select-title">Patient mode</span>
              <span className="mode-select-desc">Plain-language explanation of diagnosis and treatment approach.</span>
            </button>
          </div>
          <button className="link-button" onClick={editProfile}>
            &larr; Edit profile
          </button>
        </section>
      )}

      {step === "results" && (
        <section className="wizard-panel wizard-panel-wide">
          <div className="results-actions">
            <button className="link-button" onClick={editProfile}>
              &larr; Edit profile
            </button>
            <button className="link-button" onClick={changeMode}>
              Change mode
            </button>
          </div>

          <div className="agent-toggle">
            <button className={resultsView === "nccn" ? "active" : ""} onClick={() => setResultsView("nccn")}>
              NCCN Agent
            </button>
            <button className={resultsView === "trials" ? "active" : ""} onClick={() => setResultsView("trials")}>
              Clinical Trials Agent
            </button>
          </div>

          <div className="results-content">
            {resultsView === "nccn" && (
              <>
                {error && <div className="error-banner">{error}</div>}
                {loading && <p className="empty-state">Generating&hellip;</p>}
                {!loading && result?.mode === "clinician" && <ClinicianCard card={result.data} />}
                {!loading && result?.mode === "patient" && <PatientExplanation explanation={result.data} />}
              </>
            )}

            {resultsView === "trials" && (
              <ClinicalTrials data={trials} loading={trialsLoading} error={trialsError} attemptedLocation={attemptedLocation} />
            )}
          </div>
        </section>
      )}
    </div>
  );
}
