import type { BankingTransferInput, TransferPurposeId } from '../domain/transfers';
import type { GateResponse } from '../api/types';

export function buildTransferInput({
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

export function formatMoney(amount: number, currency = 'KRW') {
  return `${amount.toLocaleString()} ${currency}`;
}

export function isGateResponse(value: unknown): value is GateResponse {
  return (
    typeof value === 'object' &&
    value !== null &&
    'gate_id' in value &&
    'gate_type' in value &&
    'status' in value
  );
}
