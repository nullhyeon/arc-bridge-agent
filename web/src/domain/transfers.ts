import type { TransferRequest } from '../api/client';

export type TransferPurposeId = 'tuition' | 'housing_deposit' | 'living_expense' | 'other';

export interface BankingTransferInput {
  bankName: string;
  accountNumber: string;
  payeeName: string;
  amount: number;
  purposeId: TransferPurposeId;
  senderMemo: string;
  receiverMemo: string;
}

export const transferPurposeOptions: Array<{ id: TransferPurposeId; label: string }> = [
  { id: 'tuition', label: '등록금' },
  { id: 'housing_deposit', label: '보증금' },
  { id: 'living_expense', label: '생활비' },
  { id: 'other', label: '기타' },
];

export function transferPurposeLabel(purposeId?: string | null) {
  return transferPurposeOptions.find((option) => option.id === purposeId)?.label ?? '기타';
}

export function buildTransferRequest(input: BankingTransferInput): TransferRequest {
  if (input.purposeId === 'tuition') {
    return {
      amount: input.amount,
      currency: 'KRW',
      purpose_id: 'tuition',
      payee_name: input.payeeName,
      expected_payee_name: 'Jeonbuk Global University',
      evidence_document_types: ['tuition_invoice', 'admission_letter'],
    };
  }

  if (input.purposeId === 'housing_deposit') {
    return {
      amount: input.amount,
      currency: 'KRW',
      purpose_id: 'housing_deposit',
      payee_name: input.payeeName,
      expected_payee_name: 'Park Jisoo',
      evidence_document_types: [],
    };
  }

  return {
    amount: input.amount,
    currency: 'KRW',
    purpose_id: input.purposeId,
    payee_name: input.payeeName,
    expected_payee_name: input.payeeName,
    evidence_document_types: [],
  };
}
