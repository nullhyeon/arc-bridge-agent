import type { DocumentType, PlaybookId } from '../api/types';

export interface DocumentSlot {
  documentType: DocumentType;
  label: string;
  description: string;
}

export interface PlaybookOption {
  id: PlaybookId;
  label: string;
  purpose: string;
  defaultApplicant: {
    full_name: string;
    birth_date: string;
    nationality: string;
    arrival_date: string;
    self_declared_purpose: string;
    requested_financial_tasks: string[];
  };
  requiredDocuments: DocumentSlot[];
}

export const playbooks: Record<PlaybookId, PlaybookOption> = {
  student: {
    id: 'student',
    label: 'Student',
    purpose: '유학생 제한계좌 및 정착금융',
    defaultApplicant: {
      full_name: 'Zhang Wei',
      birth_date: '2001-03-15',
      nationality: 'China',
      arrival_date: '2026-06-01',
      self_declared_purpose: 'study',
      requested_financial_tasks: ['limited_account', 'housing_deposit', 'tuition'],
    },
    requiredDocuments: [
      { documentType: 'passport', label: '여권', description: 'Identity baseline' },
      { documentType: 'visa', label: '비자', description: 'D-2/D-4 체류 목적 확인' },
      { documentType: 'admission_letter', label: '입학허가서', description: '학교 및 학생명 확인' },
      { documentType: 'tuition_invoice', label: '등록금 고지서', description: '등록금 송금 근거' },
      { documentType: 'residence_proof', label: '거주증빙', description: '국내 거주지 확인' },
    ],
  },
  foreign_worker: {
    id: 'foreign_worker',
    label: 'Foreign Worker',
    purpose: '외국인 근로자 제한계좌 및 급여 수취',
    defaultApplicant: {
      full_name: 'Maria Santos',
      birth_date: '1995-11-02',
      nationality: 'Philippines',
      arrival_date: '2026-06-01',
      self_declared_purpose: 'work',
      requested_financial_tasks: ['limited_account', 'salary_receipt', 'monthly_rent'],
    },
    requiredDocuments: [
      { documentType: 'passport', label: '여권', description: 'Identity baseline' },
      { documentType: 'visa', label: '비자', description: 'E/H 계열 체류 목적 확인' },
      { documentType: 'employment_contract', label: '고용계약서', description: '근로관계 확인' },
      { documentType: 'workplace_confirmation', label: '재직/근무지 확인서', description: '근무지 확인' },
      { documentType: 'residence_proof', label: '거주증빙', description: '국내 거주지 확인' },
    ],
  },
};

export function requiredDocumentsForPlaybook(playbookId: PlaybookId): DocumentSlot[] {
  return playbooks[playbookId].requiredDocuments;
}
