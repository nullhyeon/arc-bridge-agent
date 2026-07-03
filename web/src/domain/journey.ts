import type { GateType } from '../api/types';
import type { CustomerLanguage } from './language';

export type JourneyStage =
  | 'case_setup'
  | 'document_upload'
  | 'onboarding_review'
  | 'limited_account'
  | 'banking'
  | 'transfer_review'
  | 'arc_upload'
  | 'conversion_review'
  | 'completed';

export interface StageSnapshot {
  caseId?: string;
  gateType?: GateType;
  accountStatus: 'none' | 'limited' | 'standard';
  nextNode?: string | null;
  onboardingStatus?: string;
}

export const journeyStages: Array<{ id: JourneyStage; label: string }> = [
  { id: 'case_setup', label: '고객정보' },
  { id: 'document_upload', label: '서류 제출' },
  { id: 'onboarding_review', label: '서류 확인 중' },
  { id: 'limited_account', label: '제한계좌' },
  { id: 'banking', label: '입금/송금' },
  { id: 'transfer_review', label: '송금 확인' },
  { id: 'arc_upload', label: 'ARC 등록' },
  { id: 'conversion_review', label: '일반계좌 전환' },
  { id: 'completed', label: '완료' },
];

const journeyStageLabels = {
  ko: {
    case_setup: '고객정보',
    document_upload: '서류 제출',
    onboarding_review: '서류 확인 중',
    limited_account: '제한계좌',
    banking: '입금/송금',
    transfer_review: '송금 확인',
    arc_upload: 'ARC 등록',
    conversion_review: '일반계좌 전환',
    completed: '완료',
  },
  en: {
    case_setup: 'Customer info',
    document_upload: 'Documents',
    onboarding_review: 'Under review',
    limited_account: 'Limited account',
    banking: 'Banking',
    transfer_review: 'Transfer check',
    arc_upload: 'ARC upload',
    conversion_review: 'Account conversion',
    completed: 'Complete',
  },
  zh: {
    case_setup: '客户信息',
    document_upload: '资料提交',
    onboarding_review: '审核中',
    limited_account: '限制账户',
    banking: '存取汇款',
    transfer_review: '汇款确认',
    arc_upload: 'ARC 登记',
    conversion_review: '普通账户转换',
    completed: '完成',
  },
} satisfies Record<CustomerLanguage, Record<JourneyStage, string>>;

export function journeyStagesForLanguage(language: CustomerLanguage) {
  const labels = journeyStageLabels[language];
  return journeyStages.map((stage) => ({ ...stage, label: labels[stage.id] }));
}

// Gate type and next node are transient (a refresh can render before the
// gate list loads), so each stage also matches the persisted onboarding
// status to keep the rail from regressing to an earlier step.
export function stageFromSnapshot(snapshot: StageSnapshot): JourneyStage {
  if (snapshot.onboardingStatus === 'COMPLETED' || snapshot.accountStatus === 'standard') {
    return 'completed';
  }
  if (
    snapshot.gateType === 'arc_conversion_decision'
    || snapshot.onboardingStatus === 'ARC_CONVERSION_READY'
  ) {
    return 'conversion_review';
  }
  if (snapshot.nextNode === 'receive_arc_document') return 'arc_upload';
  if (snapshot.gateType === 'transaction_exception_review') return 'transfer_review';
  if (
    snapshot.accountStatus === 'limited'
    || snapshot.onboardingStatus === 'LIMITED_ACCOUNT_ACTIVE'
    || snapshot.onboardingStatus === 'SETTLEMENT_MODE_ACTIVE'
  ) {
    return 'banking';
  }
  if (
    snapshot.gateType === 'onboarding_officer_decision'
    || snapshot.onboardingStatus === 'OFFICER_DECISION_PENDING'
  ) {
    return 'onboarding_review';
  }
  if (snapshot.caseId) return 'document_upload';
  return 'case_setup';
}
