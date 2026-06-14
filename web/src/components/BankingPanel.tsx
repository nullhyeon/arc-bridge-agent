import { ArrowDownLeft, ArrowRightLeft, ArrowUpRight, Banknote, ReceiptText } from 'lucide-react';
import { useState } from 'react';
import type { BankingAccountResponse, BankingTransactionResponse, GateResponse } from '../api/types';
import { accountStateLabel, displayAccountNumber } from '../domain/accountDisplay';
import type { CustomerLanguage } from '../domain/language';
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
  language = 'ko',
}: {
  account: BankingAccountResponse;
  transactions: BankingTransactionResponse[];
  onDeposit: () => void;
  onTransfer: (input: BankingTransferInput) => Promise<BankingTransactionResponse | void> | BankingTransactionResponse | void;
  onReviewRequired?: (gate: GateResponse) => void;
  isBusy: boolean;
  accountStatus: 'limited' | 'standard';
  language?: CustomerLanguage;
}) {
  const [isTransferOpen, setTransferOpen] = useState(false);
  const dailyAvailable = Math.max(0, account.daily_transfer_limit - successfulTransferTotal(transactions));
  const copy = bankingCopy[language];

  return (
    <section className="workspace-panel banking-workspace">
      <div className="section-heading">
        <Banknote size={18} aria-hidden="true" />
        <div>
          <p className="eyebrow">{copy.eyebrow}</p>
          <h1>{copy.title}</h1>
        </div>
      </div>

      <div className="banking-account-card">
        <div className="banking-account-card__top">
          <div>
            <span>{accountStatus === 'standard' ? copy.standardAccount : copy.limitedAccount}</span>
            <strong>{displayAccountNumber(account.account_id)}</strong>
          </div>
          <StatusBadge tone={accountStatus === 'standard' ? 'success' : 'info'} label={accountStateLabel(accountStatus, language)} />
        </div>
        <div className="banking-balance">
          <span>{copy.balance}</span>
          <strong>{formatMoney(account.balance, account.currency)}</strong>
        </div>
        <div className="banking-limit-grid">
          <div>
            <span>{copy.dailyAvailable}</span>
            <strong>{formatMoney(dailyAvailable, account.currency)}</strong>
            {dailyAvailable === 0 ? <small>{copy.dailyLimitUsed}</small> : null}
          </div>
          <div>
            <span>{copy.dailyLimit}</span>
            <strong>{formatMoney(account.daily_transfer_limit, account.currency)}</strong>
          </div>
          <div>
            <span>{copy.accountState}</span>
            <strong>{accountStateLabel(accountStatus, language)}</strong>
          </div>
        </div>
      </div>

      <div className="banking-action-row">
        <button className="secondary-button" disabled={isBusy} type="button" onClick={onDeposit}>
          <ArrowDownLeft size={17} aria-hidden="true" />
          {copy.deposit}
        </button>
        <button className="primary-button" disabled={isBusy} type="button" onClick={() => setTransferOpen(true)}>
          <ArrowRightLeft size={17} aria-hidden="true" />
          {copy.transfer}
        </button>
      </div>

      <section className="transaction-feed" aria-label={copy.transactionHistory}>
        <div className="transaction-feed-header">
          <div>
            <p className="eyebrow">{copy.recentUse}</p>
            <h2>{copy.transactionHistory}</h2>
          </div>
          <ReceiptText size={18} aria-hidden="true" />
        </div>
        {transactions.length === 0 ? (
          <p className="empty-state">{copy.emptyTransactions}</p>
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
                  <StatusBadge tone={statusTone(transaction.status)} label={statusLabel(transaction.status, language)} />
                </div>
                <span>
                  {formatTransactionTime(transaction.created_at)} · {transferPurposeLabel(transaction.purpose_id, language)}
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
          language={language}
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

function statusLabel(status: string, language: CustomerLanguage = 'ko') {
  if (status === 'PENDING_REVIEW') {
    if (language === 'en') return 'Checking before transfer';
    if (language === 'zh') return '执行前确认中';
    return '실행 전 확인 중';
  }
  if (status === 'FAILED') {
    if (language === 'en') return 'Failed';
    if (language === 'zh') return '失败';
    return '실패';
  }
  if (language === 'en') return 'Complete';
  if (language === 'zh') return '完成';
  return '완료';
}

const bankingCopy = {
  ko: {
    eyebrow: '계좌 이용',
    title: '입금/송금',
    limitedAccount: '제한계좌',
    standardAccount: '일반계좌',
    balance: '잔액',
    dailyAvailable: '오늘 송금 가능액',
    dailyLimitUsed: '오늘 이용 가능한 한도를 모두 사용했습니다.',
    dailyLimit: '일일 송금한도',
    accountState: '계좌 상태',
    deposit: '생활비 입금',
    transfer: '송금하기',
    recentUse: '최근 이용내역',
    transactionHistory: '거래내역',
    emptyTransactions: '아직 거래내역이 없습니다.',
  },
  en: {
    eyebrow: 'Account use',
    title: 'Deposit / Transfer',
    limitedAccount: 'Limited account',
    standardAccount: 'Standard account',
    balance: 'Balance',
    dailyAvailable: 'Available to transfer today',
    dailyLimitUsed: 'You have used today’s available transfer limit.',
    dailyLimit: 'Daily transfer limit',
    accountState: 'Account status',
    deposit: 'Living expense deposit',
    transfer: 'Transfer',
    recentUse: 'Recent activity',
    transactionHistory: 'Transaction history',
    emptyTransactions: 'No transactions yet.',
  },
  zh: {
    eyebrow: '账户使用',
    title: '存入 / 汇款',
    limitedAccount: '限制账户',
    standardAccount: '普通账户',
    balance: '余额',
    dailyAvailable: '今日可汇款金额',
    dailyLimitUsed: '今日可用额度已全部使用。',
    dailyLimit: '每日汇款限额',
    accountState: '账户状态',
    deposit: '生活费入金',
    transfer: '汇款',
    recentUse: '最近使用记录',
    transactionHistory: '交易记录',
    emptyTransactions: '暂无交易记录。',
  },
} satisfies Record<CustomerLanguage, Record<string, string>>;
