import type { JourneyStage } from '../domain/journey';
import type { CustomerLanguage } from '../domain/language';

type CustomerStatusChatCopy = {
  readonly launcher: string;
  readonly drawerLabel: string;
  readonly title: string;
  readonly close: string;
  readonly currentStageLabel: string;
  readonly promptLabel: string;
  readonly messagesLabel: string;
  readonly privacyNotice: string;
  readonly inputLabel: string;
  readonly placeholder: string;
  readonly send: string;
  readonly historyError: string;
  readonly answerError: string;
};

export const customerStatusChatCopy = {
  ko: {
    launcher: '도움말',
    drawerLabel: '신청 도움말',
    title: '신청 도움말',
    close: '닫기',
    currentStageLabel: '현재 단계',
    promptLabel: '추천 질문',
    messagesLabel: '도움말 대화',
    privacyNotice: '개인정보, 비밀번호, 인증번호는 입력하지 마세요.',
    inputLabel: '질문 입력',
    placeholder: '신청 진행에 대해 질문해 주세요',
    send: '보내기',
    historyError: '대화 내역을 불러오지 못했습니다.',
    answerError: '답변을 생성하지 못했습니다.',
  },
  en: {
    launcher: 'Help',
    drawerLabel: 'Application help',
    title: 'Application help',
    close: 'Close',
    currentStageLabel: 'Current step',
    promptLabel: 'Recommended questions',
    messagesLabel: 'Help conversation',
    privacyNotice: 'Do not enter personal information, passwords, or verification codes.',
    inputLabel: 'Enter a question',
    placeholder: 'Ask about your application',
    send: 'Send',
    historyError: 'Could not load the chat history.',
    answerError: 'Could not create an answer.',
  },
  zh: {
    launcher: '帮助',
    drawerLabel: '申请帮助',
    title: '申请帮助',
    close: '关闭',
    currentStageLabel: '当前阶段',
    promptLabel: '推荐问题',
    messagesLabel: '帮助对话',
    privacyNotice: '请勿输入个人信息、密码或验证码。',
    inputLabel: '输入问题',
    placeholder: '请咨询申请进度',
    send: '发送',
    historyError: '无法加载对话记录。',
    answerError: '无法生成回答。',
  },
} as const satisfies Record<CustomerLanguage, CustomerStatusChatCopy>;

export const customerStatusChatStagePrompts = {
  ko: {
    case_setup: ['신청에 필요한 정보는 무엇인가요?', '정보 입력 후 다음 단계는 무엇인가요?'],
    document_upload: ['어떤 서류를 올려야 하나요?', '서류를 다시 제출해야 할 때는 어떻게 하나요?'],
    onboarding_review: ['왜 서류 확인 중인가요?', '제가 추가로 준비할 서류가 있나요?'],
    limited_account: ['제한계좌는 어떤 상태인가요?', '지금 사용할 수 있는 기능은 무엇인가요?'],
    banking: ['송금 전에 어떤 점을 확인하나요?', '거래 내역은 어디에서 확인하나요?'],
    transfer_review: ['왜 송금이 보류되었나요?', '보증금 송금에 필요한 서류가 있나요?'],
    arc_upload: ['ARC 등록 후 무엇이 바뀌나요?', 'ARC 파일은 어떤 형식으로 올리나요?'],
    conversion_review: ['일반계좌 전환은 왜 검토 중인가요?', '추가 확인이 필요한 경우 어떻게 알 수 있나요?'],
    completed: ['현재 처리가 완료된 건가요?', '완료 후 이용할 수 있는 서비스는 무엇인가요?'],
  },
  en: {
    case_setup: ['What information do I need?', 'What happens after I enter my details?'],
    document_upload: ['Which documents should I upload?', 'How do I resubmit a document?'],
    onboarding_review: ['Why are my documents under review?', 'Is there anything else I can prepare?'],
    limited_account: ['What does a limited account mean?', 'What can I use right now?'],
    banking: ['What should I check before sending money?', 'Where can I see transaction history?'],
    transfer_review: ['Why is my transfer on hold?', 'Which documents are needed for a deposit transfer?'],
    arc_upload: ['What changes after I register my ARC?', 'What file format should I upload?'],
    conversion_review: ['Why is standard account conversion being reviewed?', 'How will I know if more checks are needed?'],
    completed: ['Is everything complete now?', 'Which services can I use after completion?'],
  },
  zh: {
    case_setup: ['需要哪些申请信息？', '输入信息后下一步是什么？'],
    document_upload: ['需要上传哪些资料？', '需要重新提交资料时怎么办？'],
    onboarding_review: ['为什么正在确认资料？', '我还可以准备哪些资料？'],
    limited_account: ['限制账户是什么状态？', '现在可以使用哪些功能？'],
    banking: ['汇款前需要确认什么？', '在哪里查看交易记录？'],
    transfer_review: ['为什么汇款被暂停？', '保证金汇款需要哪些资料？'],
    arc_upload: ['登记 ARC 后会有什么变化？', 'ARC 文件应上传什么格式？'],
    conversion_review: ['为什么正在审核普通账户转换？', '需要追加确认时如何通知？'],
    completed: ['现在处理完成了吗？', '完成后可以使用哪些服务？'],
  },
} as const satisfies Record<CustomerLanguage, Record<JourneyStage, readonly string[]>>;
