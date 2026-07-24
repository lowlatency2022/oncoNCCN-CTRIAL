import { useState } from "react";
import type { TrialMatch, TrialSearchResponse } from "../../types/profile";
import "./ClinicalTrials.css";

interface ClinicalTrialsProps {
  data: TrialSearchResponse | null;
  loading: boolean;
  error: string | null;
  attemptedLocation?: string | null;
}

function statusTone(status: string): "positive" | "neutral" | "muted" {
  const s = status.toLowerCase();
  if (s.includes("recruiting") && !s.includes("not")) return "positive";
  if (s.includes("active") || s.includes("enrolling")) return "neutral";
  return "muted";
}

function TrialCard({ trial }: { trial: TrialMatch }) {
  const [showEligibility, setShowEligibility] = useState(false);
  const shownLocations = trial.locations.slice(0, 3);
  const extraLocationCount = trial.locations.length - shownLocations.length;

  return (
    <div className="trial-card">
      <div className="trial-header">
        <a href={trial.url} target="_blank" rel="noreferrer">
          {trial.title}
        </a>
        <span className={`trial-status-badge tone-${statusTone(trial.status)}`}>
          {trial.status.replace(/_/g, " ")}
        </span>
      </div>
      <p className="trial-nct-id">{trial.nct_id}</p>
      {trial.brief_summary && <p className="trial-summary">{trial.brief_summary}</p>}

      {trial.match_reasons.length > 0 && (
        <ul className="trial-match-reasons">
          {trial.match_reasons.map((reason, i) => (
            <li key={i}>{reason}</li>
          ))}
        </ul>
      )}

      {trial.exclusion_flags.length > 0 && (
        <ul className="trial-exclusion-flags">
          {trial.exclusion_flags.map((flag, i) => (
            <li key={i}>{flag}</li>
          ))}
        </ul>
      )}

      {shownLocations.length > 0 && (
        <div className="trial-locations">
          {shownLocations.map((loc, i) => (
            <span className="location-badge" key={i}>
              {[loc.facility, loc.city, loc.state, loc.country].filter(Boolean).join(", ")}
            </span>
          ))}
          {extraLocationCount > 0 && <span className="location-badge">+{extraLocationCount} more</span>}
        </div>
      )}

      {trial.eligibility_criteria && (
        <div className="trial-eligibility">
          <button type="button" className="eligibility-toggle" onClick={() => setShowEligibility((v) => !v)}>
            {showEligibility ? "Hide eligibility criteria" : "Show eligibility criteria"}
          </button>
          {showEligibility && <pre className="eligibility-text">{trial.eligibility_criteria}</pre>}
        </div>
      )}
    </div>
  );
}

export function ClinicalTrials({ data, loading, error, attemptedLocation }: ClinicalTrialsProps) {
  return (
    <section className="clinical-trials">
      <h3 className="clinical-trials-heading">Matching clinical trials</h3>
      <p className="clinical-trials-disclaimer">
        Pulled live from ClinicalTrials.gov based on the profile above. Eligibility must be confirmed with the trial
        site and care team &mdash; this is not a referral or enrollment.
      </p>

      {loading && <p className="empty-state">Searching ClinicalTrials.gov&hellip;</p>}
      {error && <div className="error-banner">{error}</div>}
      {!loading && !error && data && attemptedLocation && !data.location_resolved && (
        <p className="location-note">
          Couldn&rsquo;t resolve location &ldquo;{attemptedLocation}&rdquo; &mdash; showing results without a distance
          filter.
        </p>
      )}
      {!loading && !error && data && data.trials.length === 0 && (
        <p className="empty-state">No matching recruiting trials found. Try a wider search radius or fewer filters.</p>
      )}
      {!loading && !error && data && data.trials.length > 0 && (
        <div className="trial-list">
          {data.trials.map((trial) => (
            <TrialCard key={trial.nct_id} trial={trial} />
          ))}
        </div>
      )}
    </section>
  );
}
