import { ArrowLeft, CheckCircle2, ShieldAlert, X } from 'lucide-react';
import { useState } from 'react';
import type { BankingAccountResponse, BankingTransactionResponse, GateResponse } from '../api/types';
import type { BankingTransferInput, TransferPurposeId } from '../domain/transfers';
import { transferPurposeLabel, transferPurposeOptions } from '../domain/transfers';

type TransferStep = 'form' | 'confirm' | 'success' | 'review';

const bankOptions = ['전북은행', '국민은행', '신한은행', '하나은행', '우리은행', '카카오뱅크', '토스뱅크'];

export function TransferSlideOver({
  account,
  accountStatus,
  isBusy,
  onClose,
  onSubmit,
  onReviewRequired,
}: {
  account: BankingAccountResponse;
  accountStatus: 'limited' | 'standard';
  isBusy: boolean;
  onClose: () => void;
  onSubmit: (input: BankingTransferInput) => Promise<BankingTransactionResponse | void> | BankingTransactionResponse | void;
  onReviewRequired?: (gate: GateResponse) => void;
}) {
  const [step, setStep] = useState<TransferStep>('form');
  const [bankName, setBankName] = useState('전북은행');
  const [accountNumber, setAccountNumber] = useState('');
  const [payeeName, setPayeeName] = useState('');
  const [amountText, setAmountText] = useState('');
  const [purposeId, setPurposeId] = useState<TransferPurposeId>('tuition');
  const [senderMemo, setSenderMemo] = useState('');
  const [receiverMemo, setReceiverMemo] = useState('');
  const [isSubmitting, setSubmitting] = useState(false);
  const transferInput = buildInput({
    bankName,
    accountNumber,
    payeeName,
    amountText,
    purposeId,
    senderMemo,
    receiverMemo,
  });
  const canContinue = transferInput.amount > 0 && accountNumber.trim().length > 0 && payeeName.trim().length > 0;

  async function submitTransfer() {
    setSubmitting(true);
    try {
      const transaction = await onSubmit(transferInput);
      if (transaction?.status === 'PENDING_REVIEW') {
        setStep('review');
        const gate = transaction.agent_result_json.gate;
        if (isGateResponse(gate)) {
          window.setTimeout(() => onReviewRequired?.(gate), 1_100);
        }
        return;
      }
      setStep('success');
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="transfer-overlay">
      <button className="transfer-backdrop" aria-label="송금 창 닫기" type="button" onClick={onClose} />
      <aside className="transfer-panel" role="dialog" aria-modal="true" aria-labelledby="transfer-panel-title">
        <div className="transfer-panel-header">
          <div>
            <p className="eyebrow">Transfer</p>
            <h2 id="transfer-panel-title">송금하기</h2>
          </div>
          <button className="icon-button" aria-label="닫기" type="button" onClick={onClose}>
            <X size={18} aria-hidden="true" />
          </button>
        </div>

        {step === 'form' && (
          <form
            className="transfer-form"
            onSubmit={(event) => {
              event.preventDefault();
              if (canContinue) setStep('confirm');
            }}
          >
            <AccountSummary account={account} accountStatus={accountStatus} />

            <section className="transfer-section">
              <h3>받는 분</h3>
              <label className="transfer-field">
                <span>은행 선택</span>
                <select value={bankName} onChange={(event) => setBankName(event.target.value)}>
                  {bankOptions.map((bank) => (
                    <option key={bank} value={bank}>
                      {bank}
                    </option>
                  ))}
                </select>
              </label>
              <label className="transfer-field">
                <span>계좌번호</span>
                <input value={accountNumber} inputMode="numeric" onChange={(event) => setAccountNumber(event.target.value)} />
              </label>
              <label className="transfer-field">
                <span>받는 분 이름</span>
                <input value={payeeName} onChange={(event) => setPayeeName(event.target.value)} />
              </label>
            </section>

            <section className="transfer-section">
              <h3>보낼 금액</h3>
              <label className="transfer-field transfer-field--amount">
                <span>보낼 금액</span>
                <input value={amountText} inputMode="numeric" onChange={(event) => setAmountText(event.target.value)} />
              </label>
              <p className="transfer-helper">출금 가능 잔액 {formatMoney(account.balance, account.currency)}</p>
            </section>

            <section className="transfer-section">
              <h3>송금 구분</h3>
              <div className="transfer-purpose-options">
                {transferPurposeOptions.map((option) => (
                  <label key={option.id}>
                    <input
                      type="radio"
                      name="transfer-purpose"
                      value={option.id}
                      checked={purposeId === option.id}
                      onChange={() => setPurposeId(option.id)}
                    />
                    <span>{option.label}</span>
                  </label>
                ))}
              </div>
            </section>

            <section className="transfer-section">
              <h3>통장 표시</h3>
              <label className="transfer-field">
                <span>내 통장 표시</span>
                <input value={senderMemo} onChange={(event) => setSenderMemo(event.target.value)} />
              </label>
              <label className="transfer-field">
                <span>받는 분 통장 표시</span>
                <input value={receiverMemo} onChange={(event) => setReceiverMemo(event.target.value)} />
              </label>
            </section>

            <div className="transfer-panel-actions">
              <button className="primary-button" disabled={!canContinue || isBusy} type="submit">
                다음
              </button>
            </div>
          </form>
        )}

        {step === 'confirm' && (
          <div className="transfer-confirmation">
            <button className="text-button" type="button" onClick={() => setStep('form')}>
              <ArrowLeft size={16} aria-hidden="true" />
              이전
            </button>
            <h3>송금 정보 확인</h3>
            <dl className="transfer-confirm-list">
              <div>
                <dt>받는 분</dt>
                <dd>{transferInput.payeeName}</dd>
              </div>
              <div>
                <dt>은행 / 계좌번호</dt>
                <dd>
                  {transferInput.bankName} {transferInput.accountNumber}
                </dd>
              </div>
              <div>
                <dt>보낼 금액</dt>
                <dd>{formatMoney(transferInput.amount, account.currency)}</dd>
              </div>
              <div>
                <dt>송금 구분</dt>
                <dd>{transferPurposeLabel(transferInput.purposeId)}</dd>
              </div>
              <div>
                <dt>출금계좌</dt>
                <dd>{account.account_id}</dd>
              </div>
              <div>
                <dt>수수료</dt>
                <dd>0원</dd>
              </div>
            </dl>
            <div className="transfer-panel-actions transfer-panel-actions--split">
              <button className="secondary-button" disabled={isSubmitting} type="button" onClick={() => setStep('form')}>
                이전
              </button>
              <button className="primary-button" disabled={isSubmitting || isBusy} type="button" onClick={submitTransfer}>
                송금하기
              </button>
            </div>
          </div>
        )}

        {step === 'success' && (
          <div className="transfer-result">
            <CheckCircle2 size={34} aria-hidden="true" />
            <h3>송금이 완료되었습니다.</h3>
            <p>거래내역에서 처리 결과를 확인할 수 있습니다.</p>
            <button className="primary-button" type="button" onClick={onClose}>
              확인
            </button>
          </div>
        )}

        {step === 'review' && (
          <div className="transfer-result transfer-result--review">
            <ShieldAlert size={34} aria-hidden="true" />
            <h3>거래 확인이 필요합니다.</h3>
            <p>입력하신 송금은 담당자 확인 후 처리됩니다.</p>
          </div>
        )}
      </aside>
    </div>
  );
}

function AccountSummary({
  account,
  accountStatus,
}: {
  account: BankingAccountResponse;
  accountStatus: 'limited' | 'standard';
}) {
  return (
    <section className="transfer-account-summary">
      <span>출금계좌</span>
      <strong>{accountStatus === 'standard' ? '일반계좌' : '제한계좌'}</strong>
      <p>{account.account_id}</p>
      <small>잔액 {formatMoney(account.balance, account.currency)}</small>
    </section>
  );
}

function buildInput({
  bankName,
  accountNumber,
  payeeName,
  amountText,
  purposeId,
  senderMemo,
  receiverMemo,
}: {
  bankName: string;
  accountNumber: string;
  payeeName: string;
  amountText: string;
  purposeId: TransferPurposeId;
  senderMemo: string;
  receiverMemo: string;
}): BankingTransferInput {
  return {
    bankName,
    accountNumber: accountNumber.trim(),
    payeeName: payeeName.trim(),
    amount: Number(amountText.replace(/[^\d]/g, '')),
    purposeId,
    senderMemo: senderMemo.trim(),
    receiverMemo: receiverMemo.trim(),
  };
}

function formatMoney(amount: number, currency = 'KRW') {
  return `${amount.toLocaleString()} ${currency}`;
}

function isGateResponse(value: unknown): value is GateResponse {
  return (
    typeof value === 'object' &&
    value !== null &&
    'gate_id' in value &&
    'gate_type' in value &&
    'status' in value
  );
}
