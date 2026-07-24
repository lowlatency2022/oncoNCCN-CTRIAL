import { useState } from "react";
import type { BiomarkerInput, BiomarkerStatus, GuidelineRegion, RawFormInput, VocabResponse } from "../../types/profile";
import "./InputForm.css";

interface InputFormProps {
  mode: "clinician" | "patient" | "trials";
  vocab: VocabResponse | null;
  loading: boolean;
  submitLabel: string;
  onSubmit: (input: RawFormInput) => void;
}

const EMPTY_BIOMARKER: BiomarkerInput = { name: "", status: "unknown", detail: "" };

const LINE_OF_THERAPY_FULL_FORM: Record<string, string> = {
  "1L": "First line",
  "2L": "Second line",
  "3L+": "Third line or later",
};

const BIOMARKER_FULL_FORM: Record<string, string> = {
  ER: "Estrogen Receptor",
  PR: "Progesterone Receptor",
  HER2: "Human Epidermal growth factor Receptor 2",
  "Ki-67": "Proliferation marker",
};

export function InputForm({ mode, vocab, loading, submitLabel, onSubmit }: InputFormProps) {
  const [age, setAge] = useState("");
  const [sex, setSex] = useState("");
  const [location, setLocation] = useState("");
  const [radiusMiles, setRadiusMiles] = useState("100");
  const [ecog, setEcog] = useState("");
  const [histology, setHistology] = useState("");
  const [stageGroup, setStageGroup] = useState("");
  const [diseaseSetting, setDiseaseSetting] = useState("");
  const [lineOfTherapy, setLineOfTherapy] = useState("");
  const [region, setRegion] = useState<GuidelineRegion>("global");
  const [biomarkers, setBiomarkers] = useState<BiomarkerInput[]>([{ ...EMPTY_BIOMARKER }]);

  const required = mode === "clinician";

  function updateBiomarker(index: number, patch: Partial<BiomarkerInput>) {
    setBiomarkers((rows) => rows.map((row, i) => (i === index ? { ...row, ...patch } : row)));
  }

  function addBiomarkerRow() {
    setBiomarkers((rows) => [...rows, { ...EMPTY_BIOMARKER }]);
  }

  function removeBiomarkerRow(index: number) {
    setBiomarkers((rows) => rows.filter((_, i) => i !== index));
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const input: RawFormInput = {
      age: age ? Number(age) : null,
      sex: sex || null,
      location: location || null,
      radius_miles: radiusMiles ? Number(radiusMiles) : null,
      ecog: ecog ? Number(ecog) : null,
      region,
      histology: histology || null,
      stage_group: stageGroup || null,
      disease_setting: diseaseSetting || null,
      tnm: null,
      line_of_therapy: lineOfTherapy || null,
      biomarkers: biomarkers.filter((b) => b.name).map((b) => ({ ...b, detail: b.detail || null })),
      metastatic_sites: [],
      resectable: null,
      symptoms: [],
      prior_surgery: null,
      prior_radiation: null,
      prior_systemic_therapy: [],
    };
    onSubmit(input);
  }

  return (
    <form className="input-form" onSubmit={handleSubmit}>
      <div className="form-grid">
        <label>
          Histology {required && <span className="required">*</span>}
          <select value={histology} onChange={(e) => setHistology(e.target.value)} required={required}>
            <option value="">Select...</option>
            {vocab?.histology.map((h) => (
              <option key={h} value={h}>
                {h}
              </option>
            ))}
          </select>
        </label>

        <label>
          Stage group {required && <span className="required">*</span>}
          <select value={stageGroup} onChange={(e) => setStageGroup(e.target.value)} required={required}>
            <option value="">Select...</option>
            {vocab?.stage_groups.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </label>

        <label>
          Disease setting
          <select value={diseaseSetting} onChange={(e) => setDiseaseSetting(e.target.value)}>
            <option value="">Select...</option>
            {vocab?.disease_settings.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </label>

        <label>
          Line of therapy {required && <span className="required">*</span>}
          <select value={lineOfTherapy} onChange={(e) => setLineOfTherapy(e.target.value)} required={required}>
            <option value="">Select...</option>
            {vocab?.lines_of_therapy.map((l) => (
              <option key={l} value={l}>
                {LINE_OF_THERAPY_FULL_FORM[l] ? `${l} (${LINE_OF_THERAPY_FULL_FORM[l]})` : l}
              </option>
            ))}
          </select>
        </label>

        <label title="Eastern Cooperative Oncology Group performance status">
          ECOG (Eastern Cooperative Oncology Group performance status) {required && <span className="required">*</span>}
          <select value={ecog} onChange={(e) => setEcog(e.target.value)} required={required}>
            <option value="">Select...</option>
            {[0, 1, 2, 3, 4].map((v) => (
              <option key={v} value={v}>
                {v}
              </option>
            ))}
          </select>
        </label>

        <label>
          Age
          <input type="number" min={0} max={120} value={age} onChange={(e) => setAge(e.target.value)} />
        </label>

        <label>
          Sex
          <select value={sex} onChange={(e) => setSex(e.target.value)}>
            <option value="">Select...</option>
            <option value="female">Female</option>
            <option value="male">Male</option>
            <option value="other">Other / prefer not to say</option>
          </select>
        </label>

        <label>
          Location (city, state or ZIP)
          <input
            type="text"
            placeholder="e.g. Boston, MA"
            value={location}
            onChange={(e) => setLocation(e.target.value)}
          />
        </label>

        <label>
          Trial search radius (miles)
          <input
            type="number"
            min={1}
            max={1000}
            value={radiusMiles}
            onChange={(e) => setRadiusMiles(e.target.value)}
          />
        </label>

        <label>
          Guideline region
          <select value={region} onChange={(e) => setRegion(e.target.value as GuidelineRegion)}>
            <option value="global">Global (National Comprehensive Cancer Network / National Cancer Institute)</option>
            <option value="india">India (adds Indian Council of Medical Research consensus guidance)</option>
          </select>
        </label>
      </div>

      <fieldset className="biomarker-fieldset">
        <legend>
          Biomarkers {required && <span className="required">*</span>}
        </legend>
        {biomarkers.map((row, index) => (
          <div className="biomarker-row" key={index}>
            <select value={row.name} onChange={(e) => updateBiomarker(index, { name: e.target.value })}>
              <option value="">Select biomarker...</option>
              {vocab?.biomarkers.map((b) => (
                <option key={b} value={b}>
                  {BIOMARKER_FULL_FORM[b] ? `${b} (${BIOMARKER_FULL_FORM[b]})` : b}
                </option>
              ))}
            </select>
            <select
              value={row.status}
              onChange={(e) => updateBiomarker(index, { status: e.target.value as BiomarkerStatus })}
            >
              <option value="unknown">Unknown</option>
              <option value="positive">Positive</option>
              <option value="negative">Negative</option>
            </select>
            <input
              type="text"
              placeholder="detail (e.g. TPS 60% - Tumor Proportion Score)"
              title="Tumor Proportion Score"
              value={row.detail ?? ""}
              onChange={(e) => updateBiomarker(index, { detail: e.target.value })}
            />
            {biomarkers.length > 1 && (
              <button type="button" className="remove-row" onClick={() => removeBiomarkerRow(index)}>
                Remove
              </button>
            )}
          </div>
        ))}
        <button type="button" className="add-row" onClick={addBiomarkerRow}>
          + Add biomarker
        </button>
      </fieldset>

      <button type="submit" className="submit-button" disabled={loading}>
        {loading ? (mode === "trials" ? "Searching..." : "Generating...") : submitLabel}
      </button>
    </form>
  );
}
