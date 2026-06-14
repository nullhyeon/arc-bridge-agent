import type { TransferRequest } from '../api/client';
import type { CustomerLanguage } from './language';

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

const transferPurposeLabels = {
  ko: {
    tuition: '등록금',
    housing_deposit: '보증금',
    living_expense: '생활비',
    other: '기타',
  },
  en: {
    tuition: 'Tuition',
    housing_deposit: 'Housing deposit',
    living_expense: 'Living expense',
    other: 'Other',
  },
  zh: {
    tuition: '学费',
    housing_deposit: '保证金',
    living_expense: '生活费',
    other: '其他',
  },
} satisfies Record<CustomerLanguage, Record<TransferPurposeId, string>>;

export function transferPurposeOptionsForLanguage(language: CustomerLanguage = 'ko') {
  const labels = transferPurposeLabels[language];
  return transferPurposeOptions.map((option) => ({ ...option, label: labels[option.id] }));
}

export function transferPurposeLabel(purposeId?: string | null, language: CustomerLanguage = 'ko') {
  const match = transferPurposeOptionsForLanguage(language).find((option) => option.id === purposeId);
  return match?.label ?? transferPurposeLabels[language].other;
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
