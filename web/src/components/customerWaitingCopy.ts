import type { GateType } from '../api/types';
import type { CustomerLanguage } from '../domain/language';

interface WaitingDetail {
  label: string;
  value: string;
}

interface WaitingProxyCopy {
  eyebrow: string;
  title: string;
  description: string;
  reassurance: string;
  details: readonly WaitingDetail[];
  checkingItems: readonly string[];
  primaryAction: string;
  secondaryAction?: string;
}

const koWaitingCopy = {
  onboarding_officer_decision: {
    eyebrow: '서류 확인',
    title: '거주증빙 원본 확인 중',
    description: '제출한 서류 중 거주증빙의 원본과 유효성을 담당자가 확인하고 있습니다.',
    reassurance: '지금은 추가 입력 없이 담당자 확인을 기다리는 단계입니다.',
    details: [
      { label: '다음 단계', value: '제한계좌 발급' },
      { label: '확인 항목', value: '거주지, 기숙사 확인서, 체류 목적' },
      { label: '안내 방식', value: '알림으로 안내' },
    ],
    checkingItems: [
      '제출된 거주증빙이 신청자 정보와 맞는지 확인 중입니다.',
      '제한계좌 발급 전 필요한 서류가 모두 제출됐는지 확인 중입니다.',
    ],
    primaryAction: '제출 서류 보기',
    secondaryAction: '알림 설정',
  },
  transaction_exception_review: {
    eyebrow: '송금 확인',
    title: '송금 요청 확인 중',
    description: '보증금 송금 요청이 담당자 확인 단계에 있습니다. 아직 송금되지 않았습니다.',
    reassurance: '돈은 계좌에서 빠져나가지 않았고, 확인 완료 전까지 송금은 실행되지 않습니다.',
    details: [
      { label: '요청 금액', value: '8,000,000 KRW' },
      { label: '수취인', value: 'Park Jisoo' },
      { label: '송금 목적', value: '보증금' },
    ],
    checkingItems: [
      '요청 금액이 제한계좌 기준을 초과하는지 확인 중입니다.',
      '보증금 목적 거래에 필요한 임대차계약서와 계좌 증빙을 확인 중입니다.',
    ],
    primaryAction: '송금 요청 보기',
    secondaryAction: '알림 설정',
  },
  arc_conversion_decision: {
    eyebrow: '계좌 전환',
    title: '일반계좌 전환 확인 중',
    description: '제출한 ARC 정보와 기존 신청 정보를 담당자가 확인하고 있습니다.',
    reassurance: '기존 계좌와 거래내역은 유지됩니다. 전환 승인 후 한도 제한이 해제됩니다.',
    details: [
      { label: '확인 정보', value: '영문명, 생년월일, 기존 고객정보' },
      { label: '전환 효과', value: '한도 제한 해제' },
      { label: '계좌 상태', value: '기존 거래내역 유지' },
    ],
    checkingItems: [
      'ARC 원본과 기존 고객정보가 같은 사람의 정보인지 확인 중입니다.',
      '일반계좌 전환 후 적용될 계좌 상태를 확인 중입니다.',
    ],
    primaryAction: 'ARC 제출 내역 보기',
    secondaryAction: '알림 설정',
  },
} satisfies Record<GateType, WaitingProxyCopy>;

export const waitingCopy = {
  ko: koWaitingCopy,
  en: {
    onboarding_officer_decision: {
      eyebrow: 'Document check',
      title: 'Residence proof is being checked',
      description: 'A bank officer is checking the original residence proof and validity of your submitted document.',
      reassurance: 'You do not need to enter more information while this check is in progress.',
      details: [
        { label: 'Next step', value: 'Limited account issuance' },
        { label: 'Checking', value: 'Address, dormitory confirmation, purpose of stay' },
        { label: 'Notification', value: 'You will be notified' },
      ],
      checkingItems: [
        'Checking whether your residence proof matches your application.',
        'Checking that all documents needed before limited account issuance were submitted.',
      ],
      primaryAction: 'View submitted documents',
      secondaryAction: 'Notification settings',
    },
    transaction_exception_review: {
      eyebrow: 'Transfer check',
      title: 'Transfer request is being checked',
      description: 'Your housing deposit transfer request is in officer confirmation. It has not been sent yet.',
      reassurance: 'No money has left your account, and the transfer will not execute until confirmation is complete.',
      details: [
        { label: 'Amount', value: '8,000,000 KRW' },
        { label: 'Recipient', value: 'Park Jisoo' },
        { label: 'Purpose', value: 'Housing deposit' },
      ],
      checkingItems: [
        'Checking whether the requested amount exceeds limited account criteria.',
        'Checking the lease contract and account evidence needed for a housing deposit transfer.',
      ],
      primaryAction: 'View transfer request',
      secondaryAction: 'Notification settings',
    },
    arc_conversion_decision: {
      eyebrow: 'Account conversion',
      title: 'Standard account conversion is being checked',
      description: 'A bank officer is checking your ARC information against your previous application.',
      reassurance: 'Your existing account and transaction history remain. Limits are lifted after conversion approval.',
      details: [
        { label: 'Checking', value: 'English name, birth date, previous customer information' },
        { label: 'After conversion', value: 'Limit restrictions lifted' },
        { label: 'Account status', value: 'Existing history remains' },
      ],
      checkingItems: [
        'Checking whether the ARC and existing customer information belong to the same person.',
        'Checking the account status that will apply after standard account conversion.',
      ],
      primaryAction: 'View ARC submission',
      secondaryAction: 'Notification settings',
    },
  },
  zh: {
    onboarding_officer_decision: {
      eyebrow: '资料确认',
      title: '正在确认居住证明原件',
      description: '银行柜员正在确认您提交的居住证明原件及有效性。',
      reassurance: '当前无需追加输入，请等待柜员确认。',
      details: [
        { label: '下一步', value: '开立限制账户' },
        { label: '确认项目', value: '地址、宿舍确认书、停留目的' },
        { label: '通知方式', value: '通过通知告知' },
      ],
      checkingItems: [
        '正在确认提交的居住证明是否与申请人信息一致。',
        '正在确认限制账户开立前所需资料是否齐全。',
      ],
      primaryAction: '查看提交资料',
      secondaryAction: '通知设置',
    },
    transaction_exception_review: {
      eyebrow: '汇款确认',
      title: '正在确认汇款请求',
      description: '保证金汇款请求正在柜员确认中。款项尚未汇出。',
      reassurance: '资金尚未从账户扣除，确认完成前不会执行汇款。',
      details: [
        { label: '请求金额', value: '8,000,000 KRW' },
        { label: '收款人', value: 'Park Jisoo' },
        { label: '汇款目的', value: '保证金' },
      ],
      checkingItems: [
        '正在确认请求金额是否超过限制账户标准。',
        '正在确认保证金汇款所需的租赁合同和账户证明。',
      ],
      primaryAction: '查看汇款请求',
      secondaryAction: '通知设置',
    },
    arc_conversion_decision: {
      eyebrow: '账户转换',
      title: '正在确认普通账户转换',
      description: '银行柜员正在确认提交的 ARC 信息和既有申请信息。',
      reassurance: '现有账户和交易记录会保留。转换批准后将解除额度限制。',
      details: [
        { label: '确认信息', value: '英文姓名、出生日期、既有客户信息' },
        { label: '转换效果', value: '解除额度限制' },
        { label: '账户状态', value: '保留既有交易记录' },
      ],
      checkingItems: [
        '正在确认 ARC 原件与既有客户信息是否属于同一人。',
        '正在确认普通账户转换后适用的账户状态。',
      ],
      primaryAction: '查看 ARC 提交记录',
      secondaryAction: '通知设置',
    },
  },
} satisfies Record<CustomerLanguage, Record<GateType, WaitingProxyCopy>>;

export const waitingSteps = {
  ko: ['요청 접수', '담당자 확인', '결과 안내'],
  en: ['Request received', 'Officer check', 'Result notice'],
  zh: ['已受理', '柜员确认', '结果通知'],
} satisfies Record<CustomerLanguage, readonly string[]>;

export const waitingUiCopy = {
  ko: {
    progressAria: '확인 진행 단계',
    checklistHeading: '현재 확인 중인 항목',
  },
  en: {
    progressAria: 'Check progress',
    checklistHeading: 'Items being checked',
  },
  zh: {
    progressAria: '确认进度',
    checklistHeading: '正在确认的项目',
  },
} satisfies Record<CustomerLanguage, Record<string, string>>;
