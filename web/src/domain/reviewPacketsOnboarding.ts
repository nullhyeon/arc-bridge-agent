import type { DemoReviewPacket } from './reviewPackets';

export const onboardingReviewPacket = {
  title: '온보딩 심사 패킷',
  badge: '담당자 확인 필요',
  summary:
    '고객명, 체류 목적, 학교 정보는 제출 문서 간 대체로 일치합니다. D-2 / Student 목적은 유학생 온보딩 목적과 부합합니다. 다만 거주증빙 원본 및 유효성 확인 전까지 제한계좌 발급은 확정하지 않습니다.',
  chainSteps: [
    {
      label: '문서·거래 확인',
      status: 'pass',
      description: '여권·비자·입학허가서·등록금·거주 증빙을 구조화했습니다.',
    },
    {
      label: 'Rule Engine',
      status: 'review',
      description: '필수 문서와 목적은 충족되며 거주 증빙 원본 확인이 남았습니다.',
    },
    {
      label: 'Policy RAG',
      status: 'matched',
      description: '유학생 온보딩과 비정형 거주 증빙 기준 후보를 연결했습니다.',
    },
    {
      label: 'LLM Evidence',
      status: 'summary',
      description: '문서 간 이름·학교·목적 정합성을 담당자 요약으로 정리했습니다.',
    },
    {
      label: 'Human Gate',
      status: 'pending',
      description: '제한계좌 발급은 담당자 승인 후 반영됩니다.',
    },
  ],
  decisionReasons: [
    '거주증빙 원본 확인 필요',
    '기숙사 또는 주소 증빙 유효성 확인 필요',
    '제한계좌 발급 전 담당자 승인 필요',
  ],
  riskSignals: ['RESIDENCE_PROOF_REVIEW', 'MISSING_REQUIRED_EVIDENCE'],
  facts: [
    {
      label: '고객명',
      value: 'WEI ZHANG',
      detail: '여권명과 입학허가서 신청자명이 동일 고객으로 매칭되었습니다.',
      status: 'pass',
    },
    {
      label: '체류 목적',
      value: 'D-2 / Student',
      detail: '비자 목적과 입학허가서의 교육 목적이 student playbook과 일치합니다.',
      status: 'pass',
    },
    {
      label: '교육기관',
      value: 'Jeonju Global University',
      detail: '입학허가서와 등록금 고지서의 학교명이 정합합니다.',
      status: 'pass',
    },
    {
      label: '거주 증빙',
      value: 'Dormitory confirmation',
      detail: '허용 가능한 증빙 후보이나 담당자 확인 항목으로 유지됩니다.',
      status: 'review',
    },
  ],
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
      checkpoints: ['여권과 신청자 정보 일치 여부 확인', '체류 목적과 교육기관 증빙 충족 여부 확인'],
    },
    {
      refId: 'JB-KYC-DOC-04',
      title: '비정형 거주 증빙 담당자 확인 기준',
      excerpt: '기숙사 확인서와 임시 거주 확인서는 정책 근거 후보로 첨부하고 담당자가 문서 유효성을 확인합니다.',
      checkpoints: ['거주증빙 원본 유효성 확인', '제한계좌 발급 전 필수 서류 누락 여부 확인'],
    },
  ],
  agentExplanation:
    '자동 검토는 필수 문서와 목적 정합성을 확인했고, 내부 규정 후보는 담당자 확인이 필요한 기준을 제시했습니다. 문서·거래 맥락 요약은 이름, 학교, 체류 목적의 일치 여부를 정리했으며 제한계좌 발급 확정은 담당자 결정으로 처리됩니다.',
} satisfies DemoReviewPacket;
