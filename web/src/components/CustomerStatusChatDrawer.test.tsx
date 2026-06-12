import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import type { ArcBridgeApi } from '../api/client';
import type { CustomerChatResponse } from '../api/types';
import { CustomerStatusChatDrawer } from './CustomerStatusChatDrawer';

const chatResponse: CustomerChatResponse = {
  message_id: 'chat-1',
  case_id: 'case-1',
  question: '왜 심사 대기인가요?',
  answer: '현재 온보딩 심사는 담당자 검토 상태입니다.',
  current_status: {
    run_status: 'waiting_human',
    onboarding_status: 'OFFICER_DECISION_PENDING',
    gate_type: 'onboarding_officer_decision',
  },
  sources: ['case_state'],
  suggested_actions: ['담당자 검토 결과를 기다려 주세요.'],
  prohibited_decision_claims: [],
};

function apiStub(): Pick<ArcBridgeApi, 'createCustomerChatMessage' | 'listCustomerChatMessages'> {
  return {
    createCustomerChatMessage: vi.fn().mockResolvedValue(chatResponse),
    listCustomerChatMessages: vi.fn().mockResolvedValue({ messages: [] }),
  };
}

describe('CustomerStatusChatDrawer', () => {
  it('opens a Korean status chat drawer and renders the answer', async () => {
    const api = apiStub();

    render(
      <CustomerStatusChatDrawer
        api={api}
        caseId="case-1"
        activeStage="onboarding_review"
      />,
    );

    await userEvent.click(screen.getByRole('button', { name: '궁금한 점' }));
    await userEvent.click(screen.getByRole('button', { name: '왜 심사 대기인가요?' }));

    expect(api.createCustomerChatMessage).toHaveBeenCalledWith('case-1', '왜 심사 대기인가요?');
    await waitFor(() => {
      expect(screen.getByText('현재 온보딩 심사는 담당자 검토 상태입니다.')).toBeInTheDocument();
    });
    expect(screen.getByText('현재 상태 기준')).toBeInTheDocument();
  });

  it('does not open chat before a case exists', () => {
    render(
      <CustomerStatusChatDrawer
        api={apiStub()}
        caseId={undefined}
        activeStage="case_setup"
      />,
    );

    expect(screen.queryByRole('button', { name: '궁금한 점' })).not.toBeInTheDocument();
  });
});
