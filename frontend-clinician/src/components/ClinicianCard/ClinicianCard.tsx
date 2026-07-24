import type { ClinicianCardResponse } from "../../types/profile";
import "./ClinicianCard.css";

interface ClinicianCardProps {
  card: ClinicianCardResponse;
}

const SECTION_ICON: Record<string, string> = {
  category_1_preferred: "★",
  category_2a_alternatives: "◇",
  radiation: "☢",
  surgical_recommendation: "✚",
  biomarker_guided_therapy: "🧬",
  follow_up_surveillance: "↻",
  clinical_pearls: "💡",
};

export function ClinicianCard({ card }: ClinicianCardProps) {
  return (
    <div className="clinician-card">
      {card.guardrail_flags.length > 0 && (
        <div className="guardrail-banner">
          <span className="guardrail-banner-icon" aria-hidden="true">
            ⚠
          </span>
          <div>
            <p className="guardrail-banner-title">Guardrail flags raised during generation (for reviewer attention)</p>
            <ul>
              {card.guardrail_flags.map((flag, i) => (
                <li key={i}>{flag}</li>
              ))}
            </ul>
          </div>
        </div>
      )}

      {card.sections.map((section) => (
        <section key={section.key} className={`card-section ${section.grounded ? "" : "not-grounded"}`}>
          <h3>
            <span className="card-section-icon" aria-hidden="true">
              {SECTION_ICON[section.key] ?? "•"}
            </span>
            {section.title}
          </h3>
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
        Grounded in <strong>{card.grounding.total_chunks_used}</strong> retrieved chunk(s) &middot; guideline version{" "}
        {card.grounding.guideline_version} &middot; audit id {card.grounding.audit_id}
      </footer>
    </div>
  );
}
