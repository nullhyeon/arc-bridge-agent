import type { DemoReviewPacket } from './reviewPackets';

export const transactionExceptionReviewPacket = {
  title: '위험 송금 Review Packet',
  badge: 'PENDING_REVIEW Transfer',
  summary:
    '고객이 8,000,000 KRW 보증금 송금을 요청했으나 8주 정착금융 일일 송금 한도 3,000,000 KRW를 초과했고, 수취인명과 예상 임대인명이 일치하지 않습니다. 송금은 실행 전 PENDING_REVIEW로 보류되었습니다.',
  chainSteps: [
    {
      label: '문서·거래 확인',
      status: 'pass',
      description: '송금 금액, 수취인, 목적, 제한계좌 상태를 확인했습니다.',
    },
    {
      label: 'Rule Engine',
      status: 'risk',
      description: '한도 초과, 수취인 불일치, 보증금 증빙 누락을 산출했습니다.',
    },
    {
      label: 'Policy RAG',
      status: 'matched',
      description: '고액 보증금 송금과 수취인 불일치 검토 기준 후보를 찾았습니다.',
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
    '송금 수취인 Kim Minho가 기대 임대인 Park Jisoo와 일치하지 않습니다.',
    '임대차계약서와 임대인 계좌 확인 문서가 첨부되지 않았습니다.',
  ],
  riskSignals: ['LIMIT_EXCEEDED', 'PAYEE_MISMATCH', 'MISSING_REQUIRED_EVIDENCE'],
  facts: [
    {
      label: '송금 금액',
      value: '8,000,000 KRW',
      detail: '제한계좌 일일 송금 한도 3,000,000 KRW를 초과합니다.',
      status: 'risk',
    },
    {
      label: '요청 수취인',
      value: 'Kim Minho',
      detail: '송금 form에서 고객이 입력한 수취인명입니다.',
      status: 'review',
    },
    {
      label: '기대 임대인',
      value: 'Park Jisoo',
      detail: '보증금 목적 거래에서 확인되어야 할 임대인 후보와 불일치합니다.',
      status: 'risk',
    },
    {
      label: '증빙 상태',
      value: 'Lease evidence missing',
      detail: '임대차계약서와 임대인 계좌 확인 문서가 없습니다.',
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
} satisfies DemoReviewPacket;
