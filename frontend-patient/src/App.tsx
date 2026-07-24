import { useEffect, useState } from "react";
import { ApiError, generatePatient, getCancerTypes, getVocab, searchTrials } from "./api/client";
import { ClinicalTrials } from "./components/ClinicalTrials/ClinicalTrials";
import { InputForm } from "./components/InputForm/InputForm";
import { PatientExplanation } from "./components/PatientExplanation/PatientExplanation";
import type {
  CancerTypeInfo,
  PatientExplanationResponse,
  RawFormInput,
  TrialSearchResponse,
  VocabResponse,
} from "./types/profile";

type Step = "profile" | "results";
type ResultsView = "nccn" | "trials";

export default function App() {
  const [step, setStep] = useState<Step>("profile");
  const [resultsView, setResultsView] = useState<ResultsView>("nccn");

  const [cancerTypes, setCancerTypes] = useState<CancerTypeInfo[]>([]);
  const [selectedCancerType, setSelectedCancerType] = useState<string>("");
  const [vocab, setVocab] = useState<VocabResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<PatientExplanationResponse | null>(null);

  const [trials, setTrials] = useState<TrialSearchResponse | null>(null);
  const [trialsLoading, setTrialsLoading] = useState(false);
  const [trialsError, setTrialsError] = useState<string | null>(null);
  const [attemptedLocation, setAttemptedLocation] = useState<string | null>(null);

  useEffect(() => {
    getCancerTypes()
      .then((types) => {
        setCancerTypes(types);
        if (types.length > 0) setSelectedCancerType(types[0].key);
      })
      .catch(() => setError("Could not load cancer types from the backend. Is it running?"));
  }, []);

  useEffect(() => {
    if (!selectedCancerType) return;
    getVocab(selectedCancerType)
      .then(setVocab)
      .catch(() => setError("Could not load form options from the backend. Is it running?"));
  }, [selectedCancerType]);

  function handleProfileSubmit(input: RawFormInput) {
    setStep("results");
    setResultsView("nccn");
    runGeneration(input);
  }

  function runGeneration(input: RawFormInput) {
    setLoading(true);
    setError(null);
    setResult(null);

    setTrialsLoading(true);
    setTrialsError(null);
    setTrials(null);
    setAttemptedLocation(input.location ?? null);

    generatePatient(input)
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

  return (
    <div className="app-shell">
      <header className="app-header">
        <span className="brand-mark" aria-hidden="true">✦</span>
        <div>
          <h1>NCCN Patient Agent</h1>
          <p className="app-subtitle">
            Standalone v1 &middot; retrieves and cites NCCN-style guideline content &mdash; it does not make the
            treatment decision. Always confirm anything here with your care team.
          </p>
        </div>
      </header>

      <ol className="step-indicator">
        <li className={step === "profile" ? "active" : "done"}>
          <span className="step-node">{step === "profile" ? "1" : "✓"}</span>
          <span className="step-label">Your profile</span>
        </li>
        <li className={step === "results" ? "active" : ""}>
          <span className="step-node">2</span>
          <span className="step-label">Results</span>
        </li>
      </ol>

      {step === "profile" && (
        <section className="wizard-panel wizard-panel-narrow">
          <h2>Tell us about your diagnosis</h2>
          <p className="app-subtitle">This information feeds both the NCCN agent and the clinical trials search.</p>
          <InputForm
            key={selectedCancerType}
            mode="patient"
            vocab={vocab}
            cancerTypes={cancerTypes}
            selectedCancerType={selectedCancerType}
            onCancerTypeChange={setSelectedCancerType}
            loading={false}
            submitLabel="Continue"
            onSubmit={handleProfileSubmit}
          />
        </section>
      )}

      {step === "results" && (
        <section className="wizard-panel wizard-panel-wide">
          <div className="results-actions">
            <button className="link-button" onClick={editProfile}>
              &larr; Edit profile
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
                {!loading && result && <PatientExplanation explanation={result} />}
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
