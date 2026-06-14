import { Bell, CheckCircle2, ClipboardList, FileText, ShieldCheck } from 'lucide-react';
import type { GateResponse } from '../api/types';
import type { CustomerLanguage } from '../domain/language';
import { waitingCopy, waitingSteps, waitingUiCopy } from './customerWaitingCopy';

export function CustomerWaitingCard({
  gate,
  language = 'ko',
}: {
  gate: GateResponse;
  onRefresh?: () => void;
  isBusy?: boolean;
  language?: CustomerLanguage;
}) {
  const copy = waitingCopy[language][gate.gate_type];
  const steps = waitingSteps[language];
  const uiCopy = waitingUiCopy[language];

  return (
    <section className="customer-waiting-card" aria-live="polite">
      <div className="customer-waiting-card__hero">
        <div className="customer-waiting-card__icon">
          <ShieldCheck size={28} aria-hidden="true" />
        </div>
        <div>
          <span className="customer-waiting-card__eyebrow">{copy.eyebrow}</span>
          <h2>{copy.title}</h2>
          <p>{copy.description}</p>
          <strong>{copy.reassurance}</strong>
        </div>
      </div>

      <ol className="customer-waiting-steps" aria-label={uiCopy.progressAria}>
        {steps.map((step, index) => (
          <li className={index === 1 ? 'customer-waiting-steps__item--active' : ''} key={step}>
            <CheckCircle2 size={16} aria-hidden="true" />
            <span>{step}</span>
          </li>
        ))}
      </ol>

      <div className="customer-waiting-card__content">
        <dl className="customer-waiting-details">
          {copy.details.map((detail) => (
            <div key={detail.label}>
              <dt>{detail.label}</dt>
              <dd>{detail.value}</dd>
            </div>
          ))}
        </dl>

        <section className="customer-waiting-checklist" aria-label={uiCopy.checklistHeading}>
          <h3>
            <ClipboardList size={16} aria-hidden="true" />
            {uiCopy.checklistHeading}
          </h3>
          <ul>
            {copy.checkingItems.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </section>
      </div>

      <div className="customer-waiting-card__actions">
        <button type="button">
          <FileText size={16} aria-hidden="true" />
          {copy.primaryAction}
        </button>
        {copy.secondaryAction ? (
          <button type="button">
            <Bell size={16} aria-hidden="true" />
            {copy.secondaryAction}
          </button>
        ) : null}
      </div>
    </section>
  );
}
