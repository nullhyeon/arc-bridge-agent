import { UserRound } from 'lucide-react';
import { useEffect, useState } from 'react';
import type { ApplicantSummary, PlaybookId } from '../api/types';
import { playbooks } from '../domain/playbooks';

export function CaseSetupPanel({
  playbookId,
  applicant,
  onCreate,
  isBusy,
}: {
  playbookId: PlaybookId;
  applicant: ApplicantSummary;
  onCreate: (applicant: ApplicantSummary) => void;
  isBusy: boolean;
}) {
  const [form, setForm] = useState<ApplicantSummary>(applicant);
  const [tasks, setTasks] = useState(applicant.requested_financial_tasks.join(', '));

  useEffect(() => {
    setForm(applicant);
    setTasks(applicant.requested_financial_tasks.join(', '));
  }, [applicant]);

  function updateField(field: keyof Omit<ApplicantSummary, 'requested_financial_tasks'>, value: string) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  function submit() {
    onCreate({
      ...form,
      requested_financial_tasks: tasks
        .split(',')
        .map((task) => task.trim())
        .filter(Boolean),
    });
  }

  return (
    <section className="workspace-panel">
      <div className="section-heading section-heading--stacked">
        <UserRound size={18} aria-hidden="true" />
        <div>
          <p className="eyebrow">Customer View</p>
          <h1>고객정보</h1>
        </div>
      </div>
      <div className="form-grid form-grid--two">
        <label className="field">
          <span>Full name</span>
          <input value={form.full_name} onChange={(event) => updateField('full_name', event.target.value)} />
        </label>
        <label className="field">
          <span>Birth date</span>
          <input value={form.birth_date} onChange={(event) => updateField('birth_date', event.target.value)} />
        </label>
        <label className="field">
          <span>Nationality</span>
          <input value={form.nationality} onChange={(event) => updateField('nationality', event.target.value)} />
        </label>
        <label className="field">
          <span>Arrival date</span>
          <input value={form.arrival_date} onChange={(event) => updateField('arrival_date', event.target.value)} />
        </label>
        <label className="field">
          <span>Declared purpose</span>
          <input
            value={form.self_declared_purpose}
            onChange={(event) => updateField('self_declared_purpose', event.target.value)}
          />
        </label>
        <label className="field">
          <span>Requested financial tasks</span>
          <input value={tasks} onChange={(event) => setTasks(event.target.value)} />
        </label>
      </div>
      <div className="panel-footer">
        <p>{playbooks[playbookId].purpose}</p>
        <button className="primary-button" disabled={isBusy} type="button" onClick={submit}>
          Case 생성
        </button>
      </div>
    </section>
  );
}
