export type BadgeTone = 'neutral' | 'info' | 'review' | 'success' | 'danger';

export function StatusBadge({ tone, label }: { tone: BadgeTone; label: string }) {
  return <span className={`status-badge status-badge--${tone}`}>{label}</span>;
}
