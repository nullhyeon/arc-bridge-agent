import { AlertTriangle, CheckCircle2, FileSearch, ShieldCheck, XCircle } from 'lucide-react';
import type { GateResponse } from '../api/types';
import { getDemoReviewPacket, type ReviewPacketFinding } from '../domain/reviewPackets';
import { StatusBadge } from './StatusBadge';

export function OfficerReviewPanel({
  gate,
  onApprove,
  isBusy,
}: {
  gate: GateResponse;
  onApprove: () => void;
  isBusy: boolean;
}) {
  const packet = getDemoReviewPacket(gate.gate_type);

  return (
    <section className="workspace-panel officer-panel">
      <div className="section-heading section-heading--stacked">
        <FileSearch size={18} aria-hidden="true" />
        <div>
          <p className="eyebrow">Officer View</p>
          <div className="review-title-row">
            <h1>{packet.title}</h1>
            <StatusBadge tone="review" label={packet.badge} />
          </div>
        </div>
      </div>

      <div className="review-packet-stack">
        <section className="review-decision-brief">
          <div>
            <span className="review-tech-label">Rule + Policy RAG + LLM Evidence Reasoning</span>
            <h2>판단 요약</h2>
          </div>
          <p>{packet.summary}</p>
          <span className="review-gate-code">{gate.gate_type}</span>
        </section>

        <section>
          <div className="review-section-title">
            <ShieldCheck size={16} aria-hidden="true" />
            <h2>주요 확인 결과</h2>
          </div>
          <div className="review-findings-grid">
            {packet.findings.map((finding) => (
              <article className={`review-finding review-finding--${finding.status}`} key={finding.label}>
                <div>
                  <span className={`review-finding-status review-finding-status--${finding.status}`}>
                    {findingStatusLabel(finding.status)}
                  </span>
                  <h3>{finding.label}</h3>
                </div>
                <p>{finding.detail}</p>
              </article>
            ))}
          </div>
        </section>

        <section>
          <div className="review-section-title">
            <FileSearch size={16} aria-hidden="true" />
            <h2>RAG 정책 근거</h2>
          </div>
          <div className="review-policy-list">
            {packet.policyRefs.map((policyRef) => (
              <article className="review-policy-item" key={policyRef.refId}>
                <span>{policyRef.refId}</span>
                <h3>{policyRef.title}</h3>
                <p>{policyRef.excerpt}</p>
              </article>
            ))}
          </div>
        </section>

        <section className="review-agent-note">
          <div className="review-section-title">
            <AlertTriangle size={16} aria-hidden="true" />
            <h2>Agent Explanation</h2>
          </div>
          <p>{packet.agentExplanation}</p>
        </section>
      </div>

      <div className="review-actions">
        <button className="primary-button" disabled={isBusy} type="button" onClick={onApprove}>
          <CheckCircle2 size={17} aria-hidden="true" />
          Approve
        </button>
        <button className="secondary-button" disabled={isBusy} type="button">
          Request Supplement
        </button>
        <button className="secondary-button secondary-button--danger" disabled={isBusy} type="button">
          <XCircle size={17} aria-hidden="true" />
          Reject
        </button>
      </div>
    </section>
  );
}

function findingStatusLabel(status: ReviewPacketFinding['status']) {
  if (status === 'pass') return 'PASS';
  if (status === 'risk') return 'RISK';
  return 'REVIEW';
}
