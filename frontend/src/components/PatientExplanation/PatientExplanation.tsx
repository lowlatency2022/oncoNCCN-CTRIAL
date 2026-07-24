import type { PatientExplanationResponse } from "../../types/profile";
import "./PatientExplanation.css";

interface PatientExplanationProps {
  explanation: PatientExplanationResponse;
}

export function PatientExplanation({ explanation }: PatientExplanationProps) {
  return (
    <div className="patient-explanation">
      <div className="disclaimer-banner">{explanation.disclaimer}</div>

      {explanation.data_completeness_note && (
        <div className="completeness-note">{explanation.data_completeness_note}</div>
      )}

      <section className="explanation-block">
        <h3>About your diagnosis</h3>
        <p>{explanation.diagnosis_explanation}</p>
      </section>

      <section className="explanation-block">
        <h3>About biomarker testing</h3>
        <p>{explanation.biomarker_explanation}</p>
      </section>

      <section className="explanation-block">
        <h3>General treatment approaches</h3>
        {explanation.treatment_approaches.map((approach, i) => (
          <p key={i}>{approach.summary}</p>
        ))}
      </section>

      <section className="explanation-block">
        <h3>Questions to ask your care team</h3>
        <ul>
          {explanation.questions_for_care_team.map((q, i) => (
            <li key={i}>{q}</li>
          ))}
        </ul>
      </section>

      <div className="disclaimer-banner">{explanation.disclaimer}</div>
    </div>
  );
}
