import { Clock3, ShieldCheck } from 'lucide-react';
import type { GateResponse } from '../api/types';

const waitingCopy = {
  onboarding_officer_decision: {
    title: '온보딩 심사 대기',
    description: '제출한 문서를 담당자가 확인하고 있습니다. 승인되면 제한계좌 발급 단계로 이동합니다.',
  },
  transaction_exception_review: {
    title: '송금 사전심사 대기',
    description: '송금 요청이 실행 전 보류되었습니다. 담당자 확인이 끝나면 결과가 자동으로 반영됩니다.',
  },
  arc_conversion_decision: {
    title: '일반계좌 전환 심사 대기',
    description: 'ARC 정보와 기존 고객정보를 담당자가 확인하고 있습니다. 승인 후 일반계좌 전환이 완료됩니다.',
  },
};

export function CustomerWaitingCard({
  gate,
  onRefresh,
  isBusy,
}: {
  gate: GateResponse;
  onRefresh: () => void;
  isBusy: boolean;
}) {
  const copy = waitingCopy[gate.gate_type];

  return (
    <section className="customer-waiting-card" aria-live="polite">
      <div className="customer-waiting-card__icon">
        <ShieldCheck size={28} aria-hidden="true" />
      </div>
      <div>
        <span className="customer-waiting-card__eyebrow">담당자 확인 필요</span>
        <h2>{copy.title}</h2>
        <p>{copy.description}</p>
        <dl>
          <div>
            <dt>업무 ID</dt>
            <dd>{gate.gate_id}</dd>
          </div>
          <div>
            <dt>상태</dt>
            <dd>검토 대기</dd>
          </div>
        </dl>
        <button type="button" onClick={onRefresh} disabled={isBusy}>
          <Clock3 size={16} aria-hidden="true" />
          상태 새로고침
        </button>
      </div>
    </section>
  );
}
