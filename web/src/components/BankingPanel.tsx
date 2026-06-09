import { ArrowDownLeft, ArrowRightLeft, ArrowUpRight, Banknote, ReceiptText } from 'lucide-react';
import { useState } from 'react';
import type { BankingAccountResponse, BankingTransactionResponse, GateResponse } from '../api/types';
import type { BankingTransferInput } from '../domain/transfers';
import { transferPurposeLabel } from '../domain/transfers';
import { StatusBadge, type BadgeTone } from './StatusBadge';
import { TransferSlideOver } from './TransferSlideOver';

export function BankingPanel({
  account,
  transactions,
  onDeposit,
  onTransfer,
  onReviewRequired,
  isBusy,
  accountStatus,
}: {
  account: BankingAccountResponse;
  transactions: BankingTransactionResponse[];
  onDeposit: () => void;
  onTransfer: (input: BankingTransferInput) => Promise<BankingTransactionResponse | void> | BankingTransactionResponse | void;
  onReviewRequired?: (gate: GateResponse) => void;
  isBusy: boolean;
  accountStatus: 'limited' | 'standard';
}) {
  const [isTransferOpen, setTransferOpen] = useState(false);
  const dailyAvailable = Math.max(0, account.daily_transfer_limit - successfulTransferTotal(transactions));

  return (
    <section className="workspace-panel banking-workspace">
      <div className="section-heading">
        <Banknote size={18} aria-hidden="true" />
        <div>
          <p className="eyebrow">Customer View</p>
          <h1>입금/송금</h1>
        </div>
      </div>

      <div className="banking-account-card">
        <div className="banking-account-card__top">
          <div>
            <span>{accountStatus === 'standard' ? '일반계좌' : '제한계좌'}</span>
            <strong>{account.account_id}</strong>
          </div>
          <StatusBadge tone={accountStatus === 'standard' ? 'success' : 'info'} label={accountStatus === 'standard' ? '정상' : '이용중'} />
        </div>
        <div className="banking-balance">
          <span>잔액</span>
          <strong>{formatMoney(account.balance, account.currency)}</strong>
        </div>
        <div className="banking-limit-grid">
          <div>
            <span>오늘 송금 가능액</span>
            <strong>{formatMoney(dailyAvailable, account.currency)}</strong>
          </div>
          <div>
            <span>일일 송금한도</span>
            <strong>{formatMoney(account.daily_transfer_limit, account.currency)}</strong>
          </div>
          <div>
            <span>계좌 상태</span>
            <strong>{account.status}</strong>
          </div>
        </div>
      </div>

      <div className="banking-action-row">
        <button className="secondary-button" disabled={isBusy} type="button" onClick={onDeposit}>
          <ArrowDownLeft size={17} aria-hidden="true" />
          생활비 입금
        </button>
        <button className="primary-button" disabled={isBusy} type="button" onClick={() => setTransferOpen(true)}>
          <ArrowRightLeft size={17} aria-hidden="true" />
          송금하기
        </button>
      </div>

      <section className="transaction-feed" aria-label="거래내역">
        <div className="transaction-feed-header">
          <div>
            <p className="eyebrow">Account Activity</p>
            <h2>거래내역</h2>
          </div>
          <ReceiptText size={18} aria-hidden="true" />
        </div>
        {transactions.length === 0 ? (
          <p className="empty-state">아직 거래내역이 없습니다.</p>
        ) : (
          transactions.map((transaction) => (
            <article className="transaction-feed-item" key={transaction.transaction_id}>
              <div className="transaction-feed-icon">
                {transaction.transaction_type === 'DEPOSIT' ? (
                  <ArrowDownLeft size={18} aria-hidden="true" />
                ) : (
                  <ArrowUpRight size={18} aria-hidden="true" />
                )}
              </div>
              <div className="transaction-feed-main">
                <div>
                  <strong>{transaction.counterparty_name ?? counterpartyFallback(transaction)}</strong>
                  <StatusBadge tone={statusTone(transaction.status)} label={statusLabel(transaction.status)} />
                </div>
                <span>
                  {formatTransactionTime(transaction.created_at)} · {transferPurposeLabel(transaction.purpose_id)}
                </span>
              </div>
              <strong className={transaction.transaction_type === 'DEPOSIT' ? 'transaction-amount--in' : 'transaction-amount--out'}>
                {transaction.transaction_type === 'DEPOSIT' ? '+' : '-'}
                {formatMoney(transaction.amount, transaction.currency)}
              </strong>
            </article>
          ))
        )}
      </section>

      {isTransferOpen && (
        <TransferSlideOver
          account={account}
          accountStatus={accountStatus}
          isBusy={isBusy}
          onClose={() => setTransferOpen(false)}
          onSubmit={onTransfer}
          onReviewRequired={onReviewRequired}
        />
      )}
    </section>
  );
}

function successfulTransferTotal(transactions: BankingTransactionResponse[]) {
  return transactions
    .filter((transaction) => transaction.transaction_type === 'TRANSFER' && transaction.status === 'SUCCESS')
    .reduce((sum, transaction) => sum + transaction.amount, 0);
}

function formatMoney(amount: number, currency = 'KRW') {
  return `${amount.toLocaleString()} ${currency}`;
}

function counterpartyFallback(transaction: BankingTransactionResponse) {
  if (transaction.transaction_type === 'DEPOSIT') return '생활비 입금';
  return '송금';
}

function formatTransactionTime(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString('ko-KR', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  });
}

function statusTone(status: string): BadgeTone {
  if (status === 'PENDING_REVIEW') return 'review';
  if (status === 'FAILED') return 'danger';
  return 'success';
}

function statusLabel(status: string) {
  if (status === 'PENDING_REVIEW') return '확인 필요';
  if (status === 'FAILED') return '실패';
  return '완료';
}
