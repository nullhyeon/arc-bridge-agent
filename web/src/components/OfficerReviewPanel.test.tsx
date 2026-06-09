import { render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import type { GateResponse, GateType } from '../api/types';
import { OfficerReviewPanel } from './OfficerReviewPanel';

const gateTypes: GateType[] = [
  'onboarding_officer_decision',
  'transaction_exception_review',
  'arc_conversion_decision',
];

describe('OfficerReviewPanel', () => {
  it('renders the review console sections for every officer gate', () => {
    for (const gateType of gateTypes) {
      const { unmount } = render(
        <OfficerReviewPanel gate={makeGate(gateType)} isBusy={false} onApprove={vi.fn()} />,
      );

      expect(screen.getByText('문서·거래 확인')).toBeInTheDocument();
      expect(screen.getByText('Rule Engine')).toBeInTheDocument();
      expect(screen.getByText('Policy RAG')).toBeInTheDocument();
      expect(screen.getByText('LLM Evidence')).toBeInTheDocument();
      expect(screen.getByText('Human Gate')).toBeInTheDocument();
      expect(screen.getByText('판단 요약')).toBeInTheDocument();
      expect(screen.getByText('담당자 검토 사유')).toBeInTheDocument();
      expect(screen.getByText('핵심 위험 신호')).toBeInTheDocument();
      expect(screen.getByText('확인된 사실')).toBeInTheDocument();
      expect(screen.getByText('문서/거래 비교 결과')).toBeInTheDocument();
      expect(screen.getByText('RAG 정책 근거')).toBeInTheDocument();
      expect(screen.getByText('Agent Explanation')).toBeInTheDocument();
      expect(screen.getByText(gateType)).toBeInTheDocument();
      expect(screen.queryByText('Raw Event')).not.toBeInTheDocument();

      unmount();
    }
  });

  it('shows the transfer gate as a pending pre-execution review packet', () => {
    render(
      <OfficerReviewPanel
        gate={makeGate('transaction_exception_review')}
        isBusy={false}
        onApprove={vi.fn()}
      />,
    );

    expect(screen.getByText('위험 송금 Review Packet')).toBeInTheDocument();
    expect(screen.getByText('PENDING_REVIEW Transfer')).toBeInTheDocument();
    expect(screen.getAllByText(/8,000,000 KRW/).length).toBeGreaterThan(0);
    expect(screen.getByText(/송금은 실행 전 PENDING_REVIEW/)).toBeInTheDocument();
    expect(screen.getByText('LIMIT_EXCEEDED')).toBeInTheDocument();
    expect(screen.getByText('PAYEE_MISMATCH')).toBeInTheDocument();
    expect(screen.getByText('MISSING_REQUIRED_EVIDENCE')).toBeInTheDocument();
  });
});

function makeGate(gateType: GateType): GateResponse {
  return {
    gate_id: `gate-${gateType}`,
    case_id: 'case-1',
    gate_type: gateType,
    status: 'PENDING',
    source_node: 'wait_for_officer',
    resume_node: 'apply_officer_decision',
    summary: '담당자 검토가 필요합니다.',
    created_at: '2026-06-09T00:00:00Z',
  };
}
