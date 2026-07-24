import type { ClinicianCardResponse } from "../../types/profile";
import "./ClinicianCard.css";

interface ClinicianCardProps {
  card: ClinicianCardResponse;
}

export function ClinicianCard({ card }: ClinicianCardProps) {
  return (
    <div className="clinician-card">
      {card.guardrail_flags.length > 0 && (
        <div className="guardrail-banner">
          Guardrail flags raised during generation (for reviewer attention):
          <ul>
            {card.guardrail_flags.map((flag, i) => (
              <li key={i}>{flag}</li>
            ))}
          </ul>
        </div>
      )}

      {card.sections.map((section) => (
        <section key={section.key} className={`card-section ${section.grounded ? "" : "not-grounded"}`}>
          <h3>{section.title}</h3>
          <p>{section.content}</p>
          {section.citations.length > 0 && (
            <div className="citations">
              {section.citations.map((c, i) => (
                <span className="citation-badge" key={i} title={c.guideline_name}>
                  {c.section} &middot; {c.guideline_version}
                </span>
              ))}
            </div>
          )}
        </section>
      ))}

      <footer className="grounding-footer">
        Grounded in {card.grounding.total_chunks_used} retrieved chunk(s) &middot; guideline version{" "}
        {card.grounding.guideline_version} &middot; audit id {card.grounding.audit_id}
      </footer>
    </div>
  );
}
