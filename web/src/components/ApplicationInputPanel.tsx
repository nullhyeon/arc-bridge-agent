import { BriefcaseBusiness, CheckCircle2, ClipboardList, UserRound } from 'lucide-react';
import { useState, type FormEvent } from 'react';
import type { ApplicantSummary, PlaybookId } from '../api/types';
import type { CustomerLanguage } from '../domain/language';
import {
  applicationInputCopy,
  orderedApplicationTasks,
  playbookDetails,
  serviceOptions,
} from './applicationInputContent';

type ApplicantTextField =
  | 'full_name'
  | 'birth_date'
  | 'nationality'
  | 'arrival_date'
  | 'self_declared_purpose';

export function ApplicationInputPanel({
  playbookId,
  applicant,
  onContinue,
  language = 'ko',
}: {
  readonly playbookId: PlaybookId;
  readonly applicant: ApplicantSummary;
  readonly onContinue: (applicant: ApplicantSummary) => void;
  readonly language?: CustomerLanguage;
}) {
  const [form, setForm] = useState<ApplicantSummary>(applicant);
  const copy = applicationInputCopy[language];
  const details = playbookDetails[playbookId];
  const services = serviceOptions[playbookId];
  const selectedTasks = new Set(form.requested_financial_tasks);

  function updateField(field: ApplicantTextField, value: string) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  function toggleService(serviceId: string) {
    setForm((current) => {
      const nextTasks = new Set(current.requested_financial_tasks);
      if (nextTasks.has(serviceId)) {
        nextTasks.delete(serviceId);
      } else {
        nextTasks.add(serviceId);
      }
      nextTasks.add('limited_account');
      return { ...current, requested_financial_tasks: orderedApplicationTasks(playbookId, [...nextTasks]) };
    });
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    onContinue({
      ...form,
      full_name: form.full_name.trim(),
      requested_financial_tasks: orderedApplicationTasks(playbookId, form.requested_financial_tasks),
    });
  }

  return (
    <section className="workspace-panel application-input-panel">
      <form onSubmit={submit}>
        <div className="section-heading section-heading--stacked">
          <ClipboardList size={18} aria-hidden="true" />
          <div>
            <p className="eyebrow">{copy.eyebrow}</p>
            <h1>{copy.title}</h1>
            <p>{copy.description}</p>
          </div>
        </div>

        <div className="application-input-grid">
          <section className="application-input-card" aria-labelledby="application-basic-info-title">
            <h2 id="application-basic-info-title">
              <UserRound size={17} aria-hidden="true" />
              {copy.basicInfo}
            </h2>
            <div className="application-field-grid">
              <ApplicationTextField label={copy.fullName} value={form.full_name} onChange={(value) => updateField('full_name', value)} />
              <ApplicationTextField label={copy.birthDate} type="date" value={form.birth_date} onChange={(value) => updateField('birth_date', value)} />
              <ApplicationTextField label={copy.nationality} value={form.nationality} onChange={(value) => updateField('nationality', value)} />
              <ApplicationTextField label={copy.arrivalDate} type="date" value={form.arrival_date} onChange={(value) => updateField('arrival_date', value)} />
            </div>
          </section>

          <section className="application-input-card" aria-labelledby="application-stay-info-title">
            <h2 id="application-stay-info-title">
              <BriefcaseBusiness size={17} aria-hidden="true" />
              {copy.stayInfo}
            </h2>
            <div className="application-field-grid">
              <ApplicationTextField label={copy.purpose} value={details.purpose[language]} readOnly />
              <ApplicationTextField label={copy.visaStatus} value={details.visaStatus[language]} readOnly />
              <ApplicationTextField label={copy.institution} value={details.institution[language]} readOnly />
            </div>
          </section>
        </div>

        <section className="application-input-card application-input-services" aria-labelledby="application-input-services-title">
          <h2 id="application-input-services-title">
            <CheckCircle2 size={17} aria-hidden="true" />
            {copy.services}
          </h2>
          <div className="application-service-options">
            {services.map((service) => (
              <label className="application-service-option" key={service.id}>
                <input
                  aria-label={service.labels[language]}
                  type="checkbox"
                  checked={selectedTasks.has(service.id)}
                  disabled={service.required}
                  onChange={() => toggleService(service.id)}
                />
                <span>
                  <strong>{service.labels[language]}</strong>
                  <small>{service.required ? copy.requiredHint : service.descriptions[language]}</small>
                </span>
              </label>
            ))}
          </div>
        </section>

        <div className="panel-footer">
          <p>{copy.footer}</p>
          <button className="primary-button" disabled={form.full_name.trim().length === 0} type="submit">
            {copy.continue}
          </button>
        </div>
      </form>
    </section>
  );
}

function ApplicationTextField({
  label,
  value,
  onChange,
  type = 'text',
  readOnly = false,
}: {
  readonly label: string;
  readonly value: string;
  readonly onChange?: (value: string) => void;
  readonly type?: 'date' | 'text';
  readonly readOnly?: boolean;
}) {
  return (
    <label className="application-input-field">
      <span>{label}</span>
      <input
        type={type}
        value={value}
        readOnly={readOnly}
        onChange={(event) => onChange?.(event.currentTarget.value)}
      />
    </label>
  );
}
