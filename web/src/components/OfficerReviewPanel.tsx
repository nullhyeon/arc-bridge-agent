import { AlertTriangle, CheckCircle2, FileSearch, ShieldCheck, XCircle } from 'lucide-react';
import type { GateResponse, UploadedDocumentResponse } from '../api/types';
import {
  getDemoReviewPacket,
  type ReviewPacketChainStep,
  type ReviewPacketFinding,
} from '../domain/reviewPackets';
import { StatusBadge } from './StatusBadge';
import { SubmittedDocumentList } from './SubmittedDocumentList';
import './officerReviewConsole.css';

export function OfficerReviewPanel({
  gate,
  documents,
  documentDownloadUrl,
  onApprove,
  isBusy,
}: {
  gate: GateResponse;
  documents: readonly UploadedDocumentResponse[];
  documentDownloadUrl: (document: UploadedDocumentResponse) => string;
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
          <span className="review-gate-code">{gate.gate_type}</span>
        </div>
      </div>

      <ol className="review-chain" aria-label="Agent 판단 체인">
        {packet.chainSteps.map((step, index) => (
          <li className="review-chain-node" key={step.label}>
            <article className={`review-chain-step review-chain-step--${step.status}`}>
              <span>{chainStatusLabel(step.status)}</span>
              <h2>{step.label}</h2>
              <p>{step.description}</p>
            </article>
            {index < packet.chainSteps.length - 1 && <span className="review-chain-connector" aria-hidden="true" />}
          </li>
        ))}
      </ol>

      <div className="review-console-grid">
        <aside className="review-decision-lane" aria-label="담당자 결정 영역">
          <section className="review-decision-brief">
            <span className="review-tech-label">Rule + Policy RAG + LLM Evidence Reasoning</span>
            <h2>판단 요약</h2>
            <p>{packet.summary}</p>
          </section>

          <section className="review-decision-section">
            <div className="review-section-title">
              <ShieldCheck size={16} aria-hidden="true" />
              <h2>담당자 검토 사유</h2>
            </div>
            <ul className="review-reason-list">
              {packet.decisionReasons.map((reason) => (
                <li key={reason}>{reason}</li>
              ))}
            </ul>
          </section>

          <section className="review-decision-section">
            <div className="review-section-title">
              <AlertTriangle size={16} aria-hidden="true" />
              <h2>핵심 위험 신호</h2>
            </div>
            <div className="review-risk-pills">
              {packet.riskSignals.map((signal) => (
                <span key={signal}>{signal}</span>
              ))}
            </div>
          </section>

          <SubmittedDocumentList
            gateType={gate.gate_type}
            documents={documents}
            documentDownloadUrl={documentDownloadUrl}
          />

          <div className="review-actions">
            <button className="primary-button" disabled={isBusy} type="button" onClick={onApprove}>
              <CheckCircle2 size={17} aria-hidden="true" />
              승인
            </button>
            <button className="secondary-button" disabled={isBusy} type="button">
              보완 요청
            </button>
            <button className="secondary-button secondary-button--danger" disabled={isBusy} type="button">
              <XCircle size={17} aria-hidden="true" />
              거절
            </button>
          </div>
        </aside>

        <div className="review-evidence-stack">
          <section>
            <div className="review-section-title">
              <ShieldCheck size={16} aria-hidden="true" />
              <h2>확인된 사실</h2>
            </div>
            <dl className="review-fact-list">
              {packet.facts.map((fact) => (
                <div className={`review-fact review-fact--${fact.status}`} key={fact.label}>
                  <dt>{fact.label}</dt>
                  <dd>
                    <strong>{fact.value}</strong>
                    <span>{fact.detail}</span>
                  </dd>
                </div>
              ))}
            </dl>
          </section>

          <section>
            <div className="review-section-title">
              <ShieldCheck size={16} aria-hidden="true" />
              <h2>문서/거래 비교 결과</h2>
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
      </div>
    </section>
  );
}

function chainStatusLabel(status: ReviewPacketChainStep['status']) {
  switch (status) {
    case 'pass':
      return 'PASS';
    case 'risk':
      return 'RISK';
    case 'matched':
      return 'MATCHED';
    case 'summary':
      return 'SUMMARY';
    case 'pending':
      return 'PENDING';
    case 'review':
      return 'REVIEW';
    default:
      return assertNever(status);
  }
}

function findingStatusLabel(status: ReviewPacketFinding['status']) {
  switch (status) {
    case 'pass':
      return 'PASS';
    case 'risk':
      return 'RISK';
    case 'review':
      return 'REVIEW';
    default:
      return assertNever(status);
  }
}

function assertNever(value: never): never {
  throw new Error(`Unhandled review packet status: ${value}`);
}
