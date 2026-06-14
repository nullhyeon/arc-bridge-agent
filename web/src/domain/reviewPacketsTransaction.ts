import type { DemoReviewPacket } from './reviewPackets';

export const transactionExceptionReviewPacket = {
  title: '송금 사전심사 패킷',
  badge: '송금 실행 전 보류',
  summary:
    '요청 송금액 8,000,000 KRW는 제한계좌 일일 송금 한도 3,000,000 KRW를 초과합니다. 송금 목적은 보증금으로 보이며 수취인명은 임대인 후보와 일치합니다. 다만 임대인 계좌 소유 확인 문서와 보증금 목적 증빙이 부족해 확인 전까지 송금은 실행하지 않습니다.',
  chainSteps: [
    {
      label: '문서·거래 확인',
      status: 'pass',
      description: '송금 금액, 수취인, 목적, 제한계좌 상태를 확인했습니다.',
    },
    {
      label: 'Rule Engine',
      status: 'risk',
      description: '한도 초과와 임대인 계좌 증빙 부족을 산출했습니다.',
    },
    {
      label: 'Policy RAG',
      status: 'matched',
      description: '고액 보증금 송금과 임대인 계좌 확인 기준 후보를 찾았습니다.',
    },
    {
      label: 'LLM Evidence',
      status: 'summary',
      description: '거래 보류 사유를 담당자 검토 문장으로 재구성했습니다.',
    },
    {
      label: 'Human Gate',
      status: 'pending',
      description: '송금 실행은 담당자 승인 또는 거절 전까지 보류됩니다.',
    },
  ],
  decisionReasons: [
    '요청 금액이 제한계좌 일일 송금 한도 3,000,000 KRW를 초과했습니다.',
    '보증금 목적 거래에 필요한 임대차계약서 확인이 필요합니다.',
    '수취인명은 계약상 임대인 후보와 일치하나, 임대인 계좌 소유 확인 문서가 필요합니다.',
  ],
  riskSignals: ['LIMIT_EXCEEDED', 'LESSOR_ACCOUNT_UNVERIFIED', 'MISSING_REQUIRED_EVIDENCE'],
  facts: [
    {
      label: '송금 금액',
      value: '8,000,000 KRW',
      detail: '제한계좌 일일 송금 한도 3,000,000 KRW를 초과합니다.',
      status: 'risk',
    },
    {
      label: '요청 수취인',
      value: 'Park Jisoo',
      detail: '송금 form에서 고객이 입력한 수취인명이며 임대인 후보와 일치합니다.',
      status: 'pass',
    },
    {
      label: '일일 한도',
      value: '3,000,000 KRW',
      detail: '제한계좌 기준값입니다.',
      status: 'review',
    },
    {
      label: '임대인 계좌 증빙',
      value: '보완 필요',
      detail: '임대인 계좌 소유 확인 문서가 제출되지 않았습니다.',
      status: 'review',
    },
  ],
  findings: [
    {
      label: '일일 한도 초과',
      status: 'risk',
      detail: '요청 금액 8,000,000 KRW가 제한계좌 일일 송금 한도 3,000,000 KRW를 초과합니다.',
    },
    {
      label: '임대차계약서 확인 필요',
      status: 'review',
      detail: '보증금 송금 목적과 계약 당사자 확인이 필요합니다.',
    },
    {
      label: '임대인 계좌 증빙 부족',
      status: 'review',
      detail: '수취인명은 임대인 후보와 일치하지만 계좌 소유 확인 문서가 없어 담당자 확인 항목으로 남았습니다.',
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
      checkpoints: ['한도 초과 거래가 실행 전 보류 대상인지 확인', '임대차계약서와 계좌 증빙 충족성 확인'],
    },
    {
      refId: 'lessor_account_verification_policy#DOC-014',
      title: '임대인 계좌 소유 확인 기준',
      excerpt: '보증금 목적 송금에서 임대인 계좌의 소유 확인 문서가 없으면 거래 실행 전 담당자 확인 대상으로 분류합니다.',
      checkpoints: ['수취인과 계약상 임대인 동일성 확인', '계좌 명의 확인 문서 존재 여부 확인'],
    },
  ],
  agentExplanation:
    '자동 검토는 송금 금액이 제한계좌 일일 한도를 초과한 것으로 산출했습니다. 내부 규정 후보는 한도 초과와 임대인 계좌 증빙 부족에 관한 확인 기준을 제시했습니다. 문서·거래 맥락 요약은 자동 실행 대신 담당자 검토 대상으로 분류된 이유를 정리합니다.',
} satisfies DemoReviewPacket;
