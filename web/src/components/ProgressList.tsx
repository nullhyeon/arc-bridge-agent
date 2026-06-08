import { CheckCircle2, CircleDot, Loader2 } from 'lucide-react';

export interface ProgressItem {
  id: string;
  label: string;
  status: 'pending' | 'running' | 'done';
}

export function ProgressList({ items }: { items: ProgressItem[] }) {
  return (
    <ol className="progress-list">
      {items.map((item) => {
        const Icon = item.status === 'done' ? CheckCircle2 : item.status === 'running' ? Loader2 : CircleDot;

        return (
          <li className={`progress-item progress-item--${item.status}`} key={item.id}>
            <Icon size={16} aria-hidden="true" />
            <span>{item.label}</span>
          </li>
        );
      })}
    </ol>
  );
}
