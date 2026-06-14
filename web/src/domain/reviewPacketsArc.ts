import type { DemoReviewPacket } from './reviewPackets';

export const arcConversionReviewPacket = {
  title: '일반계좌 전환 패킷',
  badge: '전환 승인 검토',
  summary:
    '기존 제한계좌 고객의 일반계좌 전환 후보가 생성되었습니다. ARC 영문명, 생년월일, 기존 온보딩 정보의 동일성 확인이 필요합니다. ARC 원본 확인 전까지 일반계좌 전환은 확정하지 않습니다.',
  chainSteps: [
    {
      label: '문서·거래 확인',
      status: 'pass',
      description: 'ARC 파싱값과 기존 온보딩 고객정보를 비교했습니다.',
    },
    {
      label: 'Rule Engine',
      status: 'review',
      description: '신원 연결은 충족되며 원본 ARC 유효성 확인이 남았습니다.',
    },
    {
      label: 'Policy RAG',
      status: 'matched',
      description: 'ARC 신원 재확인과 일반계좌 전환 기준 후보를 연결했습니다.',
    },
    {
      label: 'LLM Evidence',
      status: 'summary',
      description: 'ARC와 기존 고객기록의 동일성 비교를 요약했습니다.',
    },
    {
      label: 'Human Gate',
      status: 'pending',
      description: '일반계좌 전환은 담당자 결정 후에만 확정됩니다.',
    },
  ],
  decisionReasons: [
    'ARC 원본 확인 필요',
    'ARC 정보와 기존 고객정보 동일성 확인 필요',
    '기존 제한계좌 상태 확인 필요',
  ],
  riskSignals: ['ARC_ORIGINAL_REVIEW', 'IDENTITY_MATCH_REVIEW'],
  facts: [
    {
      label: 'ARC 영문명',
      value: 'WEI ZHANG',
      detail: '여권 및 온보딩 기록의 영문명과 동일 고객으로 연결됩니다.',
      status: 'pass',
    },
    {
      label: '생년월일',
      value: '2001-03-14',
      detail: '기존 케이스의 생년월일과 일치합니다.',
      status: 'pass',
    },
    {
      label: '계좌 상태',
      value: 'ACTIVE_LIMITED',
      detail: '제한계좌 이용 이력이 동일 case_id 아래에서 유지됩니다.',
      status: 'pass',
    },
    {
      label: '전환 경계',
      value: 'Officer decision required',
      detail: 'Agent는 전환 후보와 근거만 제공하며 전환 확정은 담당자가 수행합니다.',
      status: 'review',
    },
  ],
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
      checkpoints: ['ARC 영문명과 기존 여권 정보 비교', '생년월일 및 체류 정보 원본 확인'],
    },
    {
      refId: 'limited_account_opening_policy#ACCT-004',
      title: '한도제한계좌 일반계좌 전환 기준',
      excerpt: '제한계좌 이용 이력과 신원 보강 자료가 충족되면 담당자 승인 절차를 거쳐 일반계좌 전환 후보가 됩니다.',
      checkpoints: ['기존 제한계좌 상태 확인', '일반계좌 전환 후 상태 변경 조건 확인'],
    },
  ],
  agentExplanation:
    '자동 검토는 ARC 제출 정보와 기존 온보딩 기록의 동일성을 비교했습니다. 내부 규정 후보는 신원 재확인과 일반계좌 전환 기준을 제시합니다. 문서·거래 맥락 요약은 비교 결과를 정리하며 일반계좌 전환 확정은 담당자 결정으로 처리됩니다.',
} satisfies DemoReviewPacket;
