import { ArrowLeft, CheckCircle2, ShieldAlert, X } from 'lucide-react';
import { useState } from 'react';
import type { BankingAccountResponse, BankingTransactionResponse, GateResponse } from '../api/types';
import { displayAccountNumber } from '../domain/accountDisplay';
import type { CustomerLanguage } from '../domain/language';
import type { BankingTransferInput, TransferPurposeId } from '../domain/transfers';
import { transferPurposeLabel, transferPurposeOptionsForLanguage } from '../domain/transfers';
import { TransferAccountSummary } from './TransferAccountSummary';
import { buildTransferInput, formatMoney, isGateResponse } from './transferSlideOverHelpers';
import { bankOptions, transferCopy } from './transferSlideOverCopy';

type TransferStep = 'form' | 'confirm' | 'success' | 'review';

export function TransferSlideOver({
  account,
  accountStatus,
  isBusy,
  onClose,
  onSubmit,
  onReviewRequired,
  language = 'ko',
}: {
  account: BankingAccountResponse;
  accountStatus: 'limited' | 'standard';
  isBusy: boolean;
  onClose: () => void;
  onSubmit: (input: BankingTransferInput) => Promise<BankingTransactionResponse | void> | BankingTransactionResponse | void;
  onReviewRequired?: (gate: GateResponse) => void;
  language?: CustomerLanguage;
}) {
  const copy = transferCopy[language];
  const banks = bankOptions[language];
  const purposeOptions = transferPurposeOptionsForLanguage(language);
  const [step, setStep] = useState<TransferStep>('form');
  const [bankName, setBankName] = useState(banks[0]);
  const [accountNumber, setAccountNumber] = useState('');
  const [payeeName, setPayeeName] = useState('');
  const [amountText, setAmountText] = useState('');
  const [purposeId, setPurposeId] = useState<TransferPurposeId>('tuition');
  const [senderMemo, setSenderMemo] = useState('');
  const [receiverMemo, setReceiverMemo] = useState('');
  const [isSubmitting, setSubmitting] = useState(false);
  const transferInput = buildTransferInput({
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
      <button className="transfer-backdrop" aria-label={copy.closePanel} type="button" onClick={onClose} />
      <aside className="transfer-panel" role="dialog" aria-modal="true" aria-labelledby="transfer-panel-title">
        <div className="transfer-panel-header">
          <div>
            <p className="eyebrow">{copy.eyebrow}</p>
            <h2 id="transfer-panel-title">{copy.title}</h2>
          </div>
          <button className="icon-button" aria-label={copy.close} type="button" onClick={onClose}>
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
            <TransferAccountSummary account={account} accountStatus={accountStatus} copy={copy} language={language} />

            <section className="transfer-section">
              <h3>{copy.payeeSection}</h3>
              <label className="transfer-field">
                <span>{copy.bankSelect}</span>
                <select value={bankName} onChange={(event) => setBankName(event.target.value)}>
                  {banks.map((bank) => (
                    <option key={bank} value={bank}>
                      {bank}
                    </option>
                  ))}
                </select>
              </label>
              <label className="transfer-field">
                <span>{copy.accountNumber}</span>
                <input value={accountNumber} inputMode="numeric" onChange={(event) => setAccountNumber(event.target.value)} />
              </label>
              <label className="transfer-field">
                <span>{copy.payeeName}</span>
                <input value={payeeName} onChange={(event) => setPayeeName(event.target.value)} />
              </label>
            </section>

            <section className="transfer-section">
              <h3>{copy.amountSection}</h3>
              <label className="transfer-field transfer-field--amount">
                <span>{copy.amount}</span>
                <input value={amountText} inputMode="numeric" onChange={(event) => setAmountText(event.target.value)} />
              </label>
              <p className="transfer-helper">{copy.withdrawableBalance} {formatMoney(account.balance, account.currency)}</p>
            </section>

            <section className="transfer-section">
              <h3>{copy.purposeSection}</h3>
              <p className="transfer-helper">{copy.purposeHelper}</p>
              <div className="transfer-purpose-options">
                {purposeOptions.map((option) => (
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
              <h3>{copy.memoSection}</h3>
              <label className="transfer-field">
                <span>{copy.senderMemo}</span>
                <input value={senderMemo} onChange={(event) => setSenderMemo(event.target.value)} />
              </label>
              <label className="transfer-field">
                <span>{copy.receiverMemo}</span>
                <input value={receiverMemo} onChange={(event) => setReceiverMemo(event.target.value)} />
              </label>
            </section>

            <div className="transfer-panel-actions">
              <button className="primary-button" disabled={!canContinue || isBusy} type="submit">
                {copy.next}
              </button>
            </div>
          </form>
        )}

        {step === 'confirm' && (
          <div className="transfer-confirmation">
            <button className="text-button" type="button" onClick={() => setStep('form')}>
              <ArrowLeft size={16} aria-hidden="true" />
              {copy.previous}
            </button>
            <h3>{copy.confirmTitle}</h3>
            <dl className="transfer-confirm-list">
              <div>
                <dt>{copy.payeeSection}</dt>
                <dd>{transferInput.payeeName}</dd>
              </div>
              <div>
                <dt>{copy.bankAccount}</dt>
                <dd>
                  {transferInput.bankName} {transferInput.accountNumber}
                </dd>
              </div>
              <div>
                <dt>{copy.amount}</dt>
                <dd>{formatMoney(transferInput.amount, account.currency)}</dd>
              </div>
              <div>
                <dt>{copy.purposeSection}</dt>
                <dd>{transferPurposeLabel(transferInput.purposeId, language)}</dd>
              </div>
              <div>
                <dt>{copy.withdrawAccount}</dt>
                <dd>{displayAccountNumber(account.account_id)}</dd>
              </div>
              <div>
                <dt>{copy.fee}</dt>
                <dd>{copy.freeFee}</dd>
              </div>
            </dl>
            <div className="transfer-panel-actions transfer-panel-actions--split">
              <button className="secondary-button" disabled={isSubmitting} type="button" onClick={() => setStep('form')}>
                {copy.previous}
              </button>
              <button className="primary-button" disabled={isSubmitting || isBusy} type="button" onClick={submitTransfer}>
                {copy.submit}
              </button>
            </div>
          </div>
        )}

        {step === 'success' && (
          <div className="transfer-result">
            <CheckCircle2 size={34} aria-hidden="true" />
            <h3>{copy.successTitle}</h3>
            <p>{copy.successDescription}</p>
            <button className="primary-button" type="button" onClick={onClose}>
              {copy.confirm}
            </button>
          </div>
        )}

        {step === 'review' && (
          <div className="transfer-result transfer-result--review">
            <ShieldAlert size={34} aria-hidden="true" />
            <h3>{copy.reviewTitle}</h3>
            <p>{copy.reviewDescription}</p>
            <dl className="transfer-review-summary">
              <div>
                <dt>{copy.amount}</dt>
                <dd>{formatMoney(transferInput.amount, account.currency)}</dd>
              </div>
              <div>
                <dt>{copy.payeeSection}</dt>
                <dd>{transferInput.payeeName}</dd>
              </div>
              <div>
                <dt>{copy.purposeSection}</dt>
                <dd>{transferPurposeLabel(transferInput.purposeId, language)}</dd>
              </div>
            </dl>
          </div>
        )}
      </aside>
    </div>
  );
}
