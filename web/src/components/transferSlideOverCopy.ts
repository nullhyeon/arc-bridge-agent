import type { CustomerLanguage } from '../domain/language';

export const bankOptions = {
  ko: ['전북은행', '국민은행', '신한은행', '하나은행', '우리은행', '카카오뱅크', '토스뱅크'],
  en: ['JB Bank', 'KB Kookmin Bank', 'Shinhan Bank', 'Hana Bank', 'Woori Bank', 'KakaoBank', 'Toss Bank'],
  zh: ['JB 银行', 'KB 国民银行', '新韩银行', '韩亚银行', '友利银行', 'KakaoBank', 'Toss Bank'],
} satisfies Record<CustomerLanguage, readonly string[]>;

export const transferCopy = {
  ko: {
    eyebrow: '송금',
    title: '송금하기',
    closePanel: '송금 창 닫기',
    close: '닫기',
    payeeSection: '받는 분',
    bankSelect: '은행 선택',
    accountNumber: '계좌번호',
    payeeName: '받는 분 이름',
    amountSection: '보낼 금액',
    amount: '보낼 금액',
    withdrawableBalance: '출금 가능 잔액',
    purposeSection: '송금 구분',
    purposeHelper: '일부 고액 송금은 추가 확인이 필요할 수 있습니다.',
    memoSection: '통장 표시',
    senderMemo: '내 통장 표시',
    receiverMemo: '받는 분 통장 표시',
    next: '다음',
    previous: '이전',
    confirmTitle: '송금 정보 확인',
    bankAccount: '은행 / 계좌번호',
    withdrawAccount: '출금계좌',
    fee: '수수료',
    freeFee: '0원',
    submit: '송금하기',
    successTitle: '송금이 완료되었습니다.',
    successDescription: '거래내역에서 처리 결과를 확인할 수 있습니다.',
    confirm: '확인',
    reviewTitle: '거래 확인이 필요합니다.',
    reviewDescription: '아직 송금되지 않았습니다. 입력하신 송금은 담당자 확인 후 처리됩니다.',
    balance: '잔액',
  },
  en: {
    eyebrow: 'Transfer',
    title: 'Send money',
    closePanel: 'Close transfer panel',
    close: 'Close',
    payeeSection: 'Recipient',
    bankSelect: 'Bank',
    accountNumber: 'Account number',
    payeeName: 'Recipient name',
    amountSection: 'Amount',
    amount: 'Amount',
    withdrawableBalance: 'Available balance',
    purposeSection: 'Transfer purpose',
    purposeHelper: 'Some high-value transfers may require extra confirmation.',
    memoSection: 'Passbook memo',
    senderMemo: 'Memo for my account',
    receiverMemo: 'Memo for recipient',
    next: 'Next',
    previous: 'Back',
    confirmTitle: 'Review transfer details',
    bankAccount: 'Bank / account number',
    withdrawAccount: 'From account',
    fee: 'Fee',
    freeFee: '0 KRW',
    submit: 'Send money',
    successTitle: 'Transfer complete.',
    successDescription: 'You can check the result in your transaction history.',
    confirm: 'OK',
    reviewTitle: 'This transfer needs confirmation.',
    reviewDescription: 'No money has left your account yet. This transfer will be handled after bank officer confirmation.',
    balance: 'Balance',
  },
  zh: {
    eyebrow: '汇款',
    title: '汇款',
    closePanel: '关闭汇款窗口',
    close: '关闭',
    payeeSection: '收款人',
    bankSelect: '选择银行',
    accountNumber: '账号',
    payeeName: '收款人姓名',
    amountSection: '汇款金额',
    amount: '汇款金额',
    withdrawableBalance: '可出款余额',
    purposeSection: '汇款用途',
    purposeHelper: '部分大额汇款可能需要追加确认。',
    memoSection: '账户显示',
    senderMemo: '我的账户显示',
    receiverMemo: '收款人账户显示',
    next: '下一步',
    previous: '上一步',
    confirmTitle: '确认汇款信息',
    bankAccount: '银行 / 账号',
    withdrawAccount: '出款账户',
    fee: '手续费',
    freeFee: '0 KRW',
    submit: '汇款',
    successTitle: '汇款已完成。',
    successDescription: '可在交易记录中确认处理结果。',
    confirm: '确认',
    reviewTitle: '需要确认交易。',
    reviewDescription: '款项尚未汇出。您输入的汇款将在柜员确认后处理。',
    balance: '余额',
  },
} satisfies Record<CustomerLanguage, TransferCopy>;

export type TransferCopy = Record<
  | 'eyebrow'
  | 'title'
  | 'closePanel'
  | 'close'
  | 'payeeSection'
  | 'bankSelect'
  | 'accountNumber'
  | 'payeeName'
  | 'amountSection'
  | 'amount'
  | 'withdrawableBalance'
  | 'purposeSection'
  | 'purposeHelper'
  | 'memoSection'
  | 'senderMemo'
  | 'receiverMemo'
  | 'next'
  | 'previous'
  | 'confirmTitle'
  | 'bankAccount'
  | 'withdrawAccount'
  | 'fee'
  | 'freeFee'
  | 'submit'
  | 'successTitle'
  | 'successDescription'
  | 'confirm'
  | 'reviewTitle'
  | 'reviewDescription'
  | 'balance',
  string
>;
