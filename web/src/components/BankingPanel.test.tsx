import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import type { BankingAccountResponse, BankingTransactionResponse } from '../api/types';
import type { BankingTransferInput } from '../domain/transfers';
import { BankingPanel } from './BankingPanel';

const account: BankingAccountResponse = {
  account_id: 'acct-limited-1',
  case_id: 'case-1',
  account_type: 'LIMITED',
  status: 'ACTIVE_LIMITED',
  balance: 15_000_000,
  currency: 'KRW',
  daily_transfer_limit: 3_000_000,
  created_at: '2026-06-08T00:00:00Z',
  updated_at: '2026-06-08T00:00:00Z',
};

const transactions: BankingTransactionResponse[] = [
  {
    transaction_id: 'tx-deposit',
    account_id: account.account_id,
    case_id: account.case_id,
    transaction_type: 'DEPOSIT',
    purpose_id: 'living_expense',
    amount: 15_000_000,
    currency: 'KRW',
    counterparty_name: 'Family Support',
    expected_counterparty_name: null,
    status: 'SUCCESS',
    agent_review_status: 'NORMAL',
    balance_before: 0,
    balance_after: 15_000_000,
    sandbox_result: 'SUCCESS',
    sandbox_reason_codes: [],
    event_json: {},
    agent_result_json: {},
    created_at: '2026-06-08T00:00:00Z',
    updated_at: '2026-06-08T00:00:00Z',
  },
  {
    transaction_id: 'tx-tuition',
    account_id: account.account_id,
    case_id: account.case_id,
    transaction_type: 'TRANSFER',
    purpose_id: 'tuition',
    amount: 3_500_000,
    currency: 'KRW',
    counterparty_name: 'Jeonbuk Global University',
    expected_counterparty_name: 'Jeonbuk Global University',
    status: 'SUCCESS',
    agent_review_status: 'NORMAL',
    balance_before: 15_000_000,
    balance_after: 11_500_000,
    sandbox_result: 'SUCCESS',
    sandbox_reason_codes: [],
    event_json: {},
    agent_result_json: {},
    created_at: '2026-06-08T00:10:00Z',
    updated_at: '2026-06-08T00:10:00Z',
  },
];

describe('BankingPanel', () => {
  it('renders an account-detail banking screen with feed and no preset transfer buttons', () => {
    renderBankingPanel();

    expect(screen.getByText('제한계좌')).toBeInTheDocument();
    expect(screen.getByText('잔액')).toBeInTheDocument();
    expect(screen.getByText('오늘 송금 가능액')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /생활비 입금/ })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /송금하기/ })).toBeInTheDocument();
    expect(screen.getByText('거래내역')).toBeInTheDocument();
    expect(screen.getByText('Family Support')).toBeInTheDocument();
    expect(screen.getByText('Jeonbuk Global University')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /정상 등록금 송금/ })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /위험 보증금 송금/ })).not.toBeInTheDocument();
  });

  it('opens a transfer slide-over with ordinary banking copy only', async () => {
    const user = userEvent.setup();
    renderBankingPanel();

    await user.click(screen.getByRole('button', { name: /송금하기/ }));

    const dialog = screen.getByRole('dialog', { name: '송금하기' });
    expect(within(dialog).getByText('출금계좌')).toBeInTheDocument();
    expect(within(dialog).getByLabelText('은행 선택')).toBeInTheDocument();
    expect(within(dialog).getByLabelText('계좌번호')).toBeInTheDocument();
    expect(within(dialog).getByLabelText('받는 분 이름')).toBeInTheDocument();
    expect(within(dialog).getByLabelText('보낼 금액')).toBeInTheDocument();
    expect(within(dialog).getByLabelText('내 통장 표시')).toBeInTheDocument();
    expect(within(dialog).getByLabelText('받는 분 통장 표시')).toBeInTheDocument();
    expect(dialog).not.toHaveTextContent(/Agent|RAG|Rule|Human Gate|위험 탐지|사전심사/);
  });

  it('submits transfer form values through a confirmation step', async () => {
    const user = userEvent.setup();
    const onTransfer = vi.fn();
    renderBankingPanel({ onTransfer });

    await user.click(screen.getByRole('button', { name: /송금하기/ }));
    const dialog = screen.getByRole('dialog', { name: '송금하기' });
    await user.selectOptions(within(dialog).getByLabelText('은행 선택'), '전북은행');
    await user.type(within(dialog).getByLabelText('계좌번호'), '110123456789');
    await user.type(within(dialog).getByLabelText('받는 분 이름'), 'Park Jisoo');
    await user.type(within(dialog).getByLabelText('보낼 금액'), '8000000');
    await user.click(within(dialog).getByRole('radio', { name: '보증금' }));
    await user.type(within(dialog).getByLabelText('내 통장 표시'), '보증금');
    await user.type(within(dialog).getByLabelText('받는 분 통장 표시'), 'WEI ZHANG');
    await user.click(within(dialog).getByRole('button', { name: '다음' }));

    expect(within(dialog).getByText('송금 정보 확인')).toBeInTheDocument();
    expect(within(dialog).getByText('Park Jisoo')).toBeInTheDocument();
    expect(within(dialog).getByText('8,000,000 KRW')).toBeInTheDocument();
    expect(dialog).not.toHaveTextContent(/Agent|RAG|Rule|Human Gate|위험 탐지|사전심사/);

    await user.click(within(dialog).getByRole('button', { name: '송금하기' }));

    expect(onTransfer).toHaveBeenCalledWith(expect.objectContaining({
      amount: 8_000_000,
      bankName: '전북은행',
      accountNumber: '110123456789',
      payeeName: 'Park Jisoo',
      purposeId: 'housing_deposit',
      senderMemo: '보증금',
      receiverMemo: 'WEI ZHANG',
    }));
  });
});

function renderBankingPanel({
  onTransfer,
}: {
  onTransfer?: (input: BankingTransferInput) => void;
} = {}) {
  const transferHandler = onTransfer ?? vi.fn<(input: BankingTransferInput) => void>();

  return render(
    <BankingPanel
      account={account}
      transactions={transactions}
      onDeposit={vi.fn()}
      onTransfer={transferHandler}
      isBusy={false}
      accountStatus="limited"
    />,
  );
}
