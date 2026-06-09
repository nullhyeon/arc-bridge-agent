import type { GateType } from '../api/types';

export interface ReviewPacketFinding {
  label: string;
  status: 'pass' | 'review' | 'risk';
  detail: string;
}

export interface ReviewPacketPolicyRef {
  refId: string;
  title: string;
  excerpt: string;
}

export interface DemoReviewPacket {
  title: string;
  badge: string;
  summary: string;
  findings: ReviewPacketFinding[];
  policyRefs: ReviewPacketPolicyRef[];
  agentExplanation: string;
}

const REVIEW_PACKETS = {
  onboarding_officer_decision: {
    title: '온보딩 Review Packet',
    badge: 'Limited Account Candidate',
    summary:
      '여권, 비자, 입학허가서, 등록금 고지서, 거주 증빙을 파싱한 결과 유학생 제한계좌 발급 후보로 분류되었습니다. 핵심 신원·학교·거래 목적은 일치하지만, 거주 증빙은 정책 근거 후보와 함께 담당자 최종 확인이 필요합니다.',
    findings: [
      {
        label: '신원 정보 일치',
        status: 'pass',
        detail: '여권명 WEI ZHANG과 입학허가서의 신청자명이 동일 고객으로 매칭되었습니다.',
      },
      {
        label: '체류 목적 확인',
        status: 'pass',
        detail: 'D-2 비자와 입학허가서의 교육 목적이 student playbook 허용 목적과 일치합니다.',
      },
      {
        label: '등록금 납부 목적',
        status: 'pass',
        detail: '등록금 고지서의 학교명과 입학허가서의 학교명이 Jeonju Global University로 정합합니다.',
      },
      {
        label: '거주 증빙 확인',
        status: 'review',
        detail: '기숙사 배정 확인서는 허용 가능한 거주 증빙 후보이나, 담당자 확인 후 제한계좌 개설로 이어집니다.',
      },
    ],
    policyRefs: [
      {
        refId: 'JB-FX-ONBOARD-02',
        title: '외국인 유학생 금융 온보딩 증빙 기준',
        excerpt: '유학생 제한계좌 발급 전 신원, 체류 목적, 교육기관, 초기 금융 목적을 증빙 문서로 확인해야 합니다.',
      },
      {
        refId: 'JB-KYC-DOC-04',
        title: '비정형 거주 증빙 담당자 확인 기준',
        excerpt: '기숙사 확인서와 임시 거주 확인서는 정책 근거 후보로 첨부하고 담당자가 문서 유효성을 확인합니다.',
      },
    ],
    agentExplanation:
      'Rule Engine은 필수 문서와 목적 정합성을 확인했고, Policy RAG는 담당자 확인에 필요한 내부 기준 후보를 첨부했습니다. LLM Evidence Reasoning은 문서 간 의미를 요약했지만, 제한계좌 승인 여부는 담당자 Human Gate에서 확정됩니다.',
  },
  transaction_exception_review: {
    title: '위험 송금 Review Packet',
    badge: 'PENDING_REVIEW Transfer',
    summary:
      '고객이 8,000,000 KRW 보증금 송금을 요청했으나 8주 정착금융 일일 송금 한도 3,000,000 KRW를 초과했고, 수취인명과 예상 임대인명이 일치하지 않습니다. 송금은 실행 전 PENDING_REVIEW로 보류되었습니다.',
    findings: [
      {
        label: '일일 한도 초과',
        status: 'risk',
        detail: '요청 금액 8,000,000 KRW가 제한계좌 일일 송금 한도 3,000,000 KRW를 초과합니다.',
      },
      {
        label: '수취인 불일치',
        status: 'risk',
        detail: '송금 수취인 Kim Minho가 기대 임대인 Park Jisoo와 일치하지 않아 사전심사 예외로 분류되었습니다.',
      },
      {
        label: '보증금 증빙 누락',
        status: 'review',
        detail: '임대차계약서와 임대인 계좌 확인 문서가 첨부되지 않아 담당자 확인 항목으로 남았습니다.',
      },
      {
        label: '거래 실행 상태',
        status: 'review',
        detail: 'Mock Banking API는 위험 송금을 즉시 실행하지 않고 담당자 승인 또는 거절 전까지 보류합니다.',
      },
    ],
    policyRefs: [
      {
        refId: 'settlement_transaction_review_policy#TX-007',
        title: '정착금융 고액 보증금 송금 사전심사',
        excerpt: '보증금 송금이 한도를 초과하거나 증빙이 부족한 경우 거래 실행 전 담당자 검토 상태로 유지합니다.',
      },
      {
        refId: 'document_mismatch_review_policy',
        title: '수취인·증빙 불일치 검토 기준',
        excerpt: '수취인명과 계약·청구 문서의 상대방명이 다르면 동일성 확인 전 자동 송금 처리하지 않습니다.',
      },
    ],
    agentExplanation:
      'Rule Engine은 한도 초과와 수취인 불일치를 위험 신호로 산출했고, Policy RAG는 예외 송금 검토에 필요한 정책 근거 후보를 연결했습니다. Agent는 거래를 승인하지 않고 사전심사 결과를 담당자 패킷으로 구성해 Human Gate에 올립니다.',
  },
  arc_conversion_decision: {
    title: '일반계좌 전환 Review Packet',
    badge: 'Standard Account Candidate',
    summary:
      'ARC 업로드 후 파싱된 외국인등록 정보가 기존 여권, 온보딩 기록, 제한계좌 고객번호와 연결되었습니다. Agent는 일반계좌 전환 후보로 정리했지만 전환 확정은 담당자 승인 이후에만 진행됩니다.',
    findings: [
      {
        label: 'ARC 신원 매칭',
        status: 'pass',
        detail: 'ARC 영문명과 여권 영문명이 동일 고객으로 연결되며 생년월일도 온보딩 기록과 일치합니다.',
      },
      {
        label: '기존 고객번호 연결',
        status: 'pass',
        detail: '제한계좌 고객번호와 케이스 이력이 동일 case_id 아래에서 유지되어 전환 추적이 가능합니다.',
      },
      {
        label: '체류 상태 확인',
        status: 'review',
        detail: 'ARC 체류자격과 기존 D-2 목적 간 불일치 신호는 없으나 담당자가 원본 문서 유효성을 확인해야 합니다.',
      },
      {
        label: '전환 결정 경계',
        status: 'review',
        detail: 'Agent는 전환 후보와 근거를 제시하며, 일반계좌 발급 확정은 담당자 decision으로만 반영됩니다.',
      },
    ],
    policyRefs: [
      {
        refId: 'foreign_customer_identity_policy#ARC-001',
        title: '외국인등록증 기반 신원 재확인',
        excerpt: 'ARC 등록 후 여권 및 기존 고객정보와의 동일성, 체류정보, 문서 유효성을 재확인합니다.',
      },
      {
        refId: 'limited_account_opening_policy#ACCT-004',
        title: '한도제한계좌 일반계좌 전환 기준',
        excerpt: '제한계좌 이용 이력과 신원 보강 자료가 충족되면 담당자 승인 절차를 거쳐 일반계좌 전환 후보가 됩니다.',
      },
    ],
    agentExplanation:
      'Agent는 ARC 파싱 결과를 기존 온보딩 evidence와 비교하고, Policy RAG 근거 후보를 붙여 담당자 검토 패킷을 구성했습니다. 이 단계에서도 LLM은 설명과 비교 요약만 제공하며 일반계좌 전환 결정은 담당자가 확정합니다.',
  },
} satisfies Record<GateType, DemoReviewPacket>;

export function getDemoReviewPacket(gateType: GateType): DemoReviewPacket {
  return REVIEW_PACKETS[gateType];
}
