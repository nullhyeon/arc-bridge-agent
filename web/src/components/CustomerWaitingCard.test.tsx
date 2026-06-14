import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import type { GateResponse, GateType } from '../api/types';
import { CustomerWaitingCard } from './CustomerWaitingCard';

describe('CustomerWaitingCard', () => {
  it('renders onboarding as a residence-proof status proxy', () => {
    render(<CustomerWaitingCard gate={makeGate('onboarding_officer_decision')} />);

    expect(screen.getByRole('heading', { name: '거주증빙 원본 확인 중' })).toBeInTheDocument();
    expect(screen.getByText('지금은 추가 입력 없이 담당자 확인을 기다리는 단계입니다.')).toBeInTheDocument();
    expect(screen.getByText('제한계좌 발급')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '제출 서류 보기' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '알림 설정' })).toBeInTheDocument();
  });

  it('renders transfer as held before execution', () => {
    render(<CustomerWaitingCard gate={makeGate('transaction_exception_review')} />);

    expect(screen.getByRole('heading', { name: '송금 요청 확인 중' })).toBeInTheDocument();
    expect(screen.getByText(/아직 송금되지 않았습니다/)).toBeInTheDocument();
    expect(screen.getByText('8,000,000 KRW')).toBeInTheDocument();
    expect(screen.getByText('Park Jisoo')).toBeInTheDocument();
    expect(screen.getByText('보증금')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '송금 요청 보기' })).toBeInTheDocument();
  });

  it('renders ARC conversion as account-state review', () => {
    render(<CustomerWaitingCard gate={makeGate('arc_conversion_decision')} />);

    expect(screen.getByRole('heading', { name: '일반계좌 전환 확인 중' })).toBeInTheDocument();
    expect(screen.getByText('기존 계좌와 거래내역은 유지됩니다. 전환 승인 후 한도 제한이 해제됩니다.')).toBeInTheDocument();
    expect(screen.getByText('영문명, 생년월일, 기존 고객정보')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'ARC 제출 내역 보기' })).toBeInTheDocument();
  });

  it('renders English waiting proxy copy for all gate types', () => {
    render(<CustomerWaitingCard gate={makeGate('transaction_exception_review')} language="en" />);

    expect(screen.getByRole('heading', { name: 'Transfer request is being checked' })).toBeInTheDocument();
    expect(screen.getByText(/No money has left your account/)).toBeInTheDocument();
    expect(screen.getByText('Housing deposit')).toBeInTheDocument();
    expect(screen.getByLabelText('Check progress')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'View transfer request' })).toBeInTheDocument();
    expect(screen.queryByText(/Agent|Rule|Policy RAG|Human Gate/)).not.toBeInTheDocument();
  });

  it('renders Chinese waiting proxy copy for all gate types', () => {
    render(<CustomerWaitingCard gate={makeGate('arc_conversion_decision')} language="zh" />);

    expect(screen.getByRole('heading', { name: '正在确认普通账户转换' })).toBeInTheDocument();
    expect(screen.getByText('现有账户和交易记录会保留。转换批准后将解除额度限制。')).toBeInTheDocument();
    expect(screen.getByText('解除额度限制')).toBeInTheDocument();
    expect(screen.getByLabelText('确认进度')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '查看 ARC 提交记录' })).toBeInTheDocument();
    expect(screen.queryByText(/Agent|Rule|Policy RAG|Human Gate/)).not.toBeInTheDocument();
  });

  it('keeps internal gate data and agent wording out of all waiting proxies', () => {
    for (const gateType of gateTypes) {
      const { unmount } = render(<CustomerWaitingCard gate={makeGate(gateType)} />);

      expect(screen.getByLabelText('확인 진행 단계')).toBeInTheDocument();
      expect(screen.getByText('요청 접수')).toBeInTheDocument();
      expect(screen.getByText('담당자 확인')).toBeInTheDocument();
      expect(screen.getByText('결과 안내')).toBeInTheDocument();
      expect(screen.queryByText('업무 ID')).not.toBeInTheDocument();
      expect(screen.queryByText('상태 새로고침')).not.toBeInTheDocument();
      expect(screen.queryByText(`gate-${gateType}`)).not.toBeInTheDocument();
      expect(screen.queryByText(/Agent|Rule|Policy RAG|Human Gate/)).not.toBeInTheDocument();

      unmount();
    }
  });
});

const gateTypes: readonly GateType[] = [
  'onboarding_officer_decision',
  'transaction_exception_review',
  'arc_conversion_decision',
];

function makeGate(gateType: GateType): GateResponse {
  return {
    gate_id: `gate-${gateType}`,
    case_id: 'case-1',
    gate_type: gateType,
    status: 'pending',
    source_node: 'wait_for_officer',
    resume_node: 'apply_decision',
    summary: '담당자 확인 중',
    created_at: '2026-06-12T00:00:00Z',
  };
}
