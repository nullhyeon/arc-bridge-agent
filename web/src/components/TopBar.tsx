import { Landmark, ShieldCheck } from 'lucide-react';
import type { PlaybookId } from '../api/types';
import { playbooks } from '../domain/playbooks';
import { StatusBadge } from './StatusBadge';

export function TopBar({
  playbookId,
  onPlaybookChange,
  caseId,
  accountStatus,
}: {
  playbookId: PlaybookId;
  onPlaybookChange: (playbookId: PlaybookId) => void;
  caseId?: string;
  accountStatus: 'none' | 'limited' | 'standard';
}) {
  return (
    <header className="top-bar">
      <div className="brand-lockup">
        <Landmark size={22} aria-hidden="true" />
        <div>
          <strong>전북은행 Agent Runtime</strong>
          <span>JB Bank Host Workspace</span>
        </div>
      </div>
      <label className="playbook-selector">
        <span>Playbook</span>
        <select value={playbookId} onChange={(event) => onPlaybookChange(event.target.value as PlaybookId)}>
          {Object.values(playbooks).map((playbook) => (
            <option key={playbook.id} value={playbook.id}>
              {playbook.label}
            </option>
          ))}
        </select>
      </label>
      <div className="top-status">
        <StatusBadge tone={caseId ? 'info' : 'neutral'} label={caseId ? `Case ${caseId.slice(-8)}` : 'No Case'} />
        <StatusBadge
          tone={accountStatus === 'standard' ? 'success' : accountStatus === 'limited' ? 'review' : 'neutral'}
          label={accountStatus === 'standard' ? 'Standard Account' : accountStatus === 'limited' ? 'Limited Account' : 'No Account'}
        />
        <ShieldCheck size={18} aria-hidden="true" />
      </div>
    </header>
  );
}
