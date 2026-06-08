import { ArrowRightLeft, Banknote } from 'lucide-react';
import type { BankingAccountResponse, BankingTransactionResponse } from '../api/types';
import { StatusBadge } from './StatusBadge';

export function BankingPanel({
  account,
  transactions,
  onDeposit,
  onNormalTransfer,
  onRiskyTransfer,
  isBusy,
  accountStatus,
}: {
  account: BankingAccountResponse;
  transactions: BankingTransactionResponse[];
  onDeposit: () => void;
  onNormalTransfer: () => void;
  onRiskyTransfer: () => void;
  isBusy: boolean;
  accountStatus: 'limited' | 'standard';
}) {
  return (
    <section className="workspace-panel">
      <div className="section-heading">
        <Banknote size={18} aria-hidden="true" />
        <div>
          <p className="eyebrow">Customer View</p>
          <h1>입금/송금</h1>
        </div>
      </div>
      <div className="account-strip">
        <div>
          <span>{accountStatus === 'standard' ? '일반계좌' : '제한계좌'}</span>
          <strong>{account.account_id}</strong>
        </div>
        <div>
          <span>잔액</span>
          <strong>
            {account.balance.toLocaleString()} {account.currency}
          </strong>
        </div>
        <div>
          <span>일일 송금한도</span>
          <strong>{account.daily_transfer_limit.toLocaleString()} KRW</strong>
        </div>
      </div>
      <div className="preset-grid">
        <button className="secondary-button" disabled={isBusy} type="button" onClick={onDeposit}>
          <Banknote size={17} aria-hidden="true" />
          생활비 입금
        </button>
        <button className="secondary-button" disabled={isBusy} type="button" onClick={onNormalTransfer}>
          <ArrowRightLeft size={17} aria-hidden="true" />
          정상 등록금 송금
        </button>
        <button className="primary-button" disabled={isBusy} type="button" onClick={onRiskyTransfer}>
          <ArrowRightLeft size={17} aria-hidden="true" />
          위험 보증금 송금
        </button>
      </div>
      <div className="transaction-table">
        {transactions.length === 0 ? (
          <p className="empty-state">거래 실행 후 내역이 표시됩니다.</p>
        ) : (
          transactions.map((transaction) => (
            <div className="transaction-row" key={transaction.transaction_id}>
              <span>{transaction.transaction_type}</span>
              <span>{transaction.purpose_id ?? '-'}</span>
              <strong>
                {transaction.amount.toLocaleString()} {transaction.currency}
              </strong>
              <StatusBadge
                tone={transaction.status === 'PENDING_REVIEW' ? 'review' : 'success'}
                label={transaction.status}
              />
            </div>
          ))
        )}
      </div>
    </section>
  );
}
