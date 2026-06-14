import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import type { ArcBridgeApi } from '../api/client';
import type { CustomerChatResponse } from '../api/types';
import { CustomerStatusChatDrawer } from './CustomerStatusChatDrawer';

const chatResponse: CustomerChatResponse = {
  message_id: 'chat-1',
  case_id: 'case-1',
  question: '어떤 서류를 올려야 하나요?',
  answer: '여권, 체류 자격 확인 서류, 주소 확인 서류를 준비해 주세요.',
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
  it('opens Korean application help with the current stage summary', async () => {
    const api = apiStub();

    // Given: a customer case currently on document submission.
    render(
      <CustomerStatusChatDrawer
        api={api}
        caseId="case-1"
        activeStage="document_upload"
      />,
    );

    // When: the customer opens the compact help entry.
    await userEvent.click(screen.getByRole('button', { name: '도움말' }));

    // Then: the drawer presents customer-facing help and only the compact stage strip.
    expect(screen.getByRole('heading', { name: '신청 도움말' })).toBeInTheDocument();
    expect(screen.getByText('현재 단계')).toBeInTheDocument();
    expect(screen.getByText('서류 제출')).toBeInTheDocument();
    expect(screen.getByText('개인정보, 비밀번호, 인증번호는 입력하지 마세요.')).toBeInTheDocument();
    expect(screen.queryByText('여권, 체류 자격 확인 서류, 주소 확인 서류를 준비해 주세요.')).not.toBeInTheDocument();
    expect(screen.getByRole('log', { name: '도움말 대화' })).toBeEmptyDOMElement();
    expect(screen.queryByText('현재 상태 기준')).not.toBeInTheDocument();
  });

  it('sends a recommended question from the Korean help drawer', async () => {
    const api = apiStub();

    // Given: the help drawer is open for a customer submitting documents.
    render(
      <CustomerStatusChatDrawer
        api={api}
        caseId="case-1"
        activeStage="document_upload"
      />,
    );

    await userEvent.click(screen.getByRole('button', { name: '도움말' }));

    // When: the customer chooses a recommended question.
    await userEvent.click(screen.getByRole('button', { name: '어떤 서류를 올려야 하나요?' }));

    // Then: the existing chat API flow still renders the returned answer.
    expect(api.createCustomerChatMessage).toHaveBeenCalledWith('case-1', '어떤 서류를 올려야 하나요?');
    await waitFor(() => {
      expect(screen.getByText('여권, 체류 자격 확인 서류, 주소 확인 서류를 준비해 주세요.')).toBeInTheDocument();
    });
  });

  it('shows only two recommended questions in the Korean help drawer', async () => {
    const api = apiStub();

    // Given: the help drawer is available for the document submission step.
    render(
      <CustomerStatusChatDrawer
        api={api}
        caseId="case-1"
        activeStage="document_upload"
      />,
    );

    // When: the customer opens help.
    await userEvent.click(screen.getByRole('button', { name: '도움말' }));

    // Then: suggested questions stay compact and do not dominate the drawer.
    expect(screen.getAllByRole('button', { name: /.+\?$/u })).toHaveLength(2);
  });

  it('does not open chat before a case exists', () => {
    render(
      <CustomerStatusChatDrawer
        api={apiStub()}
        caseId={undefined}
        activeStage="case_setup"
      />,
    );

    expect(screen.queryByRole('button', { name: '도움말' })).not.toBeInTheDocument();
  });
});
