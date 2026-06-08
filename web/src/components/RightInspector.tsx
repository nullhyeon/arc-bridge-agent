import { FileText } from 'lucide-react';
import type { TimelineItem } from '../domain/timeline';

export function RightInspector({
  timeline,
  selectedId,
  onSelect,
}: {
  timeline: TimelineItem[];
  selectedId?: string;
  onSelect: (id: string) => void;
}) {
  const selected = timeline.find((item) => item.id === selectedId) ?? timeline.at(-1);

  return (
    <aside className="right-inspector">
      <section className="inspector-section">
        <div className="section-heading">
          <FileText size={17} aria-hidden="true" />
          <h2>Agent Timeline</h2>
        </div>
        <div className="timeline-list">
          {timeline.length === 0 ? (
            <p className="empty-state">Agent events will appear after case creation.</p>
          ) : (
            timeline.map((item) => (
              <button
                className={`timeline-item ${item.id === selected?.id ? 'timeline-item--selected' : ''}`}
                key={item.id}
                type="button"
                onClick={() => onSelect(item.id)}
              >
                <span>{item.title}</span>
                <small>{item.kind}</small>
              </button>
            ))
          )}
        </div>
      </section>
      <section className="inspector-section inspector-section--evidence">
        <h2>Evidence</h2>
        <EvidenceBody detail={selected?.detail ?? {}} />
      </section>
    </aside>
  );
}

function EvidenceBody({ detail }: { detail: Record<string, unknown> }) {
  const riskSignals = Array.isArray(detail.risk_signals) ? detail.risk_signals : [];
  const policy = isRecord(detail.policy_assessment) ? detail.policy_assessment : undefined;
  const policyRefs = policy && Array.isArray(policy.policy_ref_ids) ? policy.policy_ref_ids : [];

  return (
    <div className="evidence-body">
      {riskSignals.length > 0 && (
        <section>
          <h3>Risk Signals</h3>
          <ul>
            {riskSignals.map((signal) => (
              <li key={String(signal)}>{String(signal)}</li>
            ))}
          </ul>
        </section>
      )}
      {policy && (
        <section>
          <h3>Policy Evidence</h3>
          {policy.summary ? <p>{String(policy.summary)}</p> : null}
          {policyRefs.length > 0 && (
            <ul>
              {policyRefs.map((ref) => (
                <li key={String(ref)}>{String(ref)}</li>
              ))}
            </ul>
          )}
        </section>
      )}
      <section>
        <h3>Raw Event</h3>
        <pre>{JSON.stringify(detail, null, 2)}</pre>
      </section>
    </div>
  );
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}
