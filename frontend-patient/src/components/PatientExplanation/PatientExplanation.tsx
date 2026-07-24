import type { PatientExplanationResponse } from "../../types/profile";
import "./PatientExplanation.css";

interface PatientExplanationProps {
  explanation: PatientExplanationResponse;
}

export function PatientExplanation({ explanation }: PatientExplanationProps) {
  return (
    <div className="patient-explanation">
      <div className="disclaimer-banner">
        <span aria-hidden="true">ℹ</span>
        <p>{explanation.disclaimer}</p>
      </div>

      {explanation.data_completeness_note && (
        <div className="completeness-note">
          <span aria-hidden="true">✎</span>
          <p>{explanation.data_completeness_note}</p>
        </div>
      )}

      <section className="explanation-block">
        <h3>
          <span className="explanation-icon" aria-hidden="true">
            🩺
          </span>
          About your diagnosis
        </h3>
        <p>{explanation.diagnosis_explanation}</p>
      </section>

      <section className="explanation-block">
        <h3>
          <span className="explanation-icon" aria-hidden="true">
            🧬
          </span>
          About biomarker testing
        </h3>
        <p>{explanation.biomarker_explanation}</p>
      </section>

      <section className="explanation-block">
        <h3>
          <span className="explanation-icon" aria-hidden="true">
            🌿
          </span>
          General treatment approaches
        </h3>
        {explanation.treatment_approaches.map((approach, i) => (
          <p key={i}>{approach.summary}</p>
        ))}
      </section>

      <section className="explanation-block explanation-block-questions">
        <h3>
          <span className="explanation-icon" aria-hidden="true">
            💬
          </span>
          Questions to ask your care team
        </h3>
        <ul>
          {explanation.questions_for_care_team.map((q, i) => (
            <li key={i}>{q}</li>
          ))}
        </ul>
      </section>

      <div className="disclaimer-banner">
        <span aria-hidden="true">ℹ</span>
        <p>{explanation.disclaimer}</p>
      </div>
    </div>
  );
}
