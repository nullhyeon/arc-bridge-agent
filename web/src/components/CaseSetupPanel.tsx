import { CheckCircle2, UserRound } from 'lucide-react';
import type { ApplicantSummary, PlaybookId } from '../api/types';
import type { CustomerLanguage } from '../domain/language';
import { customerApplicationDisplayFor } from '../domain/customerApplicationDisplay';

export function CaseSetupPanel({
  playbookId,
  applicant,
  onCreate,
  onEdit,
  isBusy,
  language = 'ko',
}: {
  playbookId: PlaybookId;
  applicant: ApplicantSummary;
  onCreate: (applicant: ApplicantSummary) => void;
  onEdit?: () => void;
  isBusy: boolean;
  language?: CustomerLanguage;
}) {
  const display = customerApplicationDisplayFor(playbookId, applicant, language);

  return (
    <section className="workspace-panel application-review-panel">
      <div className="section-heading section-heading--stacked">
        <UserRound size={18} aria-hidden="true" />
        <div>
          <p className="eyebrow">{display.eyebrow}</p>
          <h1>{display.title}</h1>
          <p>{display.description}</p>
        </div>
      </div>

      <div className="application-review-grid">
        <ApplicationInfoGroup title={display.basicInfoTitle} fields={display.basicInfo} />
        <ApplicationInfoGroup title={display.stayInfoTitle} fields={display.stayInfo} />
      </div>

      <section className="application-service-card" aria-labelledby="application-services-title">
        <div>
          <p className="eyebrow">{display.purpose}</p>
          <h2 id="application-services-title">{display.servicesTitle}</h2>
        </div>
        <ul className="application-service-list">
          {display.services.map((service) => (
            <li key={`${service.label}:${service.value}`}>
              <CheckCircle2 size={17} aria-hidden="true" />
              <span>{service.label}</span>
            </li>
          ))}
        </ul>
      </section>

      <div className="panel-footer">
        <p>{display.description}</p>
        <div className="panel-footer__actions">
          {onEdit ? (
            <button className="secondary-button" disabled={isBusy} type="button" onClick={onEdit}>
              수정하기
            </button>
          ) : null}
          <button className="primary-button" disabled={isBusy} type="button" onClick={() => onCreate(applicant)}>
            {display.submitLabel}
          </button>
        </div>
      </div>
    </section>
  );
}

function ApplicationInfoGroup({
  title,
  fields,
}: {
  title: string;
  fields: Array<{ label: string; value: string }>;
}) {
  return (
    <section className="application-info-card">
      <h2>{title}</h2>
      <dl>
        {fields.map((field) => (
          <div key={field.label}>
            <dt>{field.label}</dt>
            <dd>{field.value}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
