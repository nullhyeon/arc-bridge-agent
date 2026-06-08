import type { GateType } from '../api/types';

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
  { id: 'document_upload', label: '문서 업로드/파싱' },
  { id: 'onboarding_review', label: '온보딩 심사' },
  { id: 'limited_account', label: '제한계좌 발급' },
  { id: 'banking', label: '입금/송금' },
  { id: 'transfer_review', label: '송금 사전심사' },
  { id: 'arc_upload', label: 'ARC 등록' },
  { id: 'conversion_review', label: '일반계좌 전환' },
  { id: 'completed', label: '완료' },
];

export function stageFromSnapshot(snapshot: StageSnapshot): JourneyStage {
  if (snapshot.onboardingStatus === 'COMPLETED') return 'completed';
  if (snapshot.gateType === 'arc_conversion_decision') return 'conversion_review';
  if (snapshot.nextNode === 'receive_arc_document') return 'arc_upload';
  if (snapshot.gateType === 'transaction_exception_review') return 'transfer_review';
  if (snapshot.accountStatus === 'limited') return 'banking';
  if (snapshot.gateType === 'onboarding_officer_decision') return 'onboarding_review';
  if (snapshot.caseId) return 'document_upload';
  return 'case_setup';
}
