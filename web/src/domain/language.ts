export const customerLanguageStorageKey = 'arc-bridge-customer-language';

export const supportedCustomerLanguages = [
  { code: 'ko', label: '한국어', startLabel: '시작하기' },
  { code: 'en', label: 'English', startLabel: 'Start' },
  { code: 'zh', label: '中文', startLabel: '开始' },
] as const;

export type CustomerLanguage = (typeof supportedCustomerLanguages)[number]['code'];

const dictionary: Record<string, Partial<Record<CustomerLanguage, string>>> = {
  'languageEntry.title': {
    ko: '서비스 언어를 선택해 주세요',
    en: 'Choose your service language',
    zh: '请选择服务语言',
  },
  'languageEntry.kicker': {
    ko: 'JB은행 외국인 금융정착',
    en: 'JB Bank Foreign Resident Banking',
    zh: 'JB银行外国人金融安居',
  },
  'languageEntry.description': {
    ko: '입국 초기 서류 확인부터 제한계좌, 송금 확인, ARC 이후 일반계좌 전환까지 한 번에 진행합니다.',
    en: 'Continue from document checks to a limited account, transfer confirmation, and standard account conversion after ARC registration.',
    zh: '从入境初期资料确认、限制账户、汇款确认，到 ARC 登记后的普通账户转换，都可连续办理。',
  },
  'languageEntry.security': {
    ko: '선택한 언어는 고객 화면에만 적용되며 담당자 심사 화면은 한국어로 유지됩니다.',
    en: 'Your language choice applies to the customer service only. Officer review remains in Korean.',
    zh: '所选语言仅适用于客户页面。柜员审核页面将保持韩文。',
  },
  'languageEntry.process': {
    ko: '서류 확인 → 제한계좌 → 송금 확인 → ARC 전환',
    en: 'Document check → Limited account → Transfer check → ARC conversion',
    zh: '资料确认 → 限制账户 → 汇款确认 → ARC 转换',
  },
  'runtime.breadcrumb': {
    ko: '개인 > My뱅킹 > 외국인 금융정착',
    en: 'Personal > My Banking > Foreign Resident Banking',
    zh: '个人 > 我的银行 > 外国人金融安居',
  },
  'runtime.kicker': {
    ko: 'JB은행 디지털 금융정착 서비스',
    en: 'JB Bank Digital Settlement Banking',
    zh: 'JB银行数字金融安居服务',
  },
  'runtime.title': {
    ko: '외국인 금융정착',
    en: 'Foreign Resident Banking',
    zh: '外国人金融安居',
  },
  'runtime.description': {
    ko: '고객 제출 문서와 계좌 이벤트를 기반으로 온보딩, 제한계좌, 송금 사전 확인, ARC 전환을 진행합니다.',
    en: 'Continue onboarding, limited account use, transfer checks, and ARC conversion based on submitted documents and account events.',
    zh: '根据客户提交资料和账户事件，继续办理开户、限制账户、汇款确认和 ARC 转换。',
  },
  'toast.bankingUpdated': {
    ko: '계좌와 거래 내역이 업데이트되었습니다.',
    en: 'Your account and transaction history were updated.',
    zh: '账户和交易记录已更新。',
  },
  'toast.caseUpdated': {
    ko: '심사 상태가 업데이트되었습니다.',
    en: 'Your review status was updated.',
    zh: '审核状态已更新。',
  },
  'toast.actionFailed': {
    ko: '요청을 처리하지 못했습니다. 잠시 후 다시 시도해 주세요.',
    en: 'We could not complete your request. Please try again shortly.',
    zh: '请求处理失败，请稍后重试。',
  },
};

export function customerLanguageFromStorage(storage: Pick<Storage, 'getItem'> = window.localStorage): CustomerLanguage {
  const storedLanguage = storage.getItem(customerLanguageStorageKey);
  return isCustomerLanguage(storedLanguage) ? storedLanguage : 'ko';
}

export function saveCustomerLanguage(
  language: CustomerLanguage,
  storage: Pick<Storage, 'setItem'> = window.localStorage,
) {
  storage.setItem(customerLanguageStorageKey, language);
}

export function isCustomerLanguage(value: string | null): value is CustomerLanguage {
  return supportedCustomerLanguages.some((language) => language.code === value);
}

export function t(language: CustomerLanguage, key: string) {
  const entry = dictionary[key];
  return entry?.[language] ?? entry?.ko ?? key;
}

export function startLabelForLanguage(language: CustomerLanguage) {
  return supportedCustomerLanguages.find((item) => item.code === language)?.startLabel ?? '시작하기';
}
