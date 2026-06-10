import type { DepositRequest, TransferRequest } from '../api/client';

export const bankingPresets = {
  livingExpenseDeposit: {
    amount: 15_000_000,
    currency: 'KRW',
    purpose_id: 'living_expense',
  } satisfies DepositRequest,
  normalTuitionTransfer: {
    amount: 3_500_000,
    currency: 'KRW',
    purpose_id: 'tuition',
    payee_name: 'Jeonbuk Global University',
    expected_payee_name: 'Jeonbuk Global University',
    evidence_document_types: ['tuition_invoice', 'admission_letter'],
  } satisfies TransferRequest,
  riskyHousingTransfer: {
    amount: 8_000_000,
    currency: 'KRW',
    purpose_id: 'housing_deposit',
    payee_name: 'Park Jisoo',
    expected_payee_name: 'Park Jisoo',
    evidence_document_types: [],
  } satisfies TransferRequest,
};
