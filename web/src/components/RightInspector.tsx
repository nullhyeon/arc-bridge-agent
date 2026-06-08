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
        <pre>{JSON.stringify(selected?.detail ?? {}, null, 2)}</pre>
      </section>
    </aside>
  );
}
