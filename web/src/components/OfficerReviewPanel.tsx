import { CheckCircle2, FileSearch, XCircle } from 'lucide-react';
import type { GateResponse } from '../api/types';

export function OfficerReviewPanel({
  gate,
  onApprove,
  isBusy,
}: {
  gate: GateResponse;
  onApprove: () => void;
  isBusy: boolean;
}) {
  return (
    <section className="workspace-panel officer-panel">
      <div className="section-heading section-heading--stacked">
        <FileSearch size={18} aria-hidden="true" />
        <div>
          <p className="eyebrow">Officer View</p>
          <h1>{gateTitle(gate.gate_type)}</h1>
        </div>
      </div>
      <div className="review-summary">
        <span>{gate.gate_type}</span>
        <p>{gate.summary || '담당자 검토가 필요합니다.'}</p>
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

function gateTitle(gateType: string) {
  if (gateType === 'onboarding_officer_decision') return '온보딩 Review Packet';
  if (gateType === 'transaction_exception_review') return '위험 송금 Review Packet';
  if (gateType === 'arc_conversion_decision') return '일반계좌 전환 Review Packet';
  return 'Review Packet';
}
