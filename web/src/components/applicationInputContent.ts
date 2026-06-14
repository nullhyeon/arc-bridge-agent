import type { PlaybookId } from '../api/types';
import type { CustomerLanguage } from '../domain/language';

type ApplicationServiceOption = {
  readonly id: string;
  readonly labels: Record<CustomerLanguage, string>;
  readonly descriptions: Record<CustomerLanguage, string>;
  readonly required?: true;
};

export const applicationInputCopy = {
  ko: {
    eyebrow: '신청 정보',
    title: '신청 정보 입력',
    description: '외국인 금융정착 신청에 필요한 기본 정보를 입력해 주세요.',
    basicInfo: '기본 정보',
    stayInfo: '체류 정보',
    services: '필요한 서비스',
    fullName: '영문 이름',
    birthDate: '생년월일',
    nationality: '국적',
    arrivalDate: '입국일',
    purpose: '체류 목적',
    visaStatus: '체류 자격',
    institution: '확인 기관',
    continue: '입력 내용 확인',
    requiredHint: '기본 신청에 반드시 포함됩니다.',
    footer: '입력한 내용은 다음 화면에서 다시 확인할 수 있습니다.',
  },
  en: {
    eyebrow: 'Application information',
    title: 'Enter application information',
    description: 'Enter the basic information needed for foreign resident banking.',
    basicInfo: 'Basic information',
    stayInfo: 'Stay information',
    services: 'Needed services',
    fullName: 'English name',
    birthDate: 'Date of birth',
    nationality: 'Nationality',
    arrivalDate: 'Arrival date',
    purpose: 'Purpose of stay',
    visaStatus: 'Visa status',
    institution: 'Reference institution',
    continue: 'Review information',
    requiredHint: 'Included in every application.',
    footer: 'You can review these details on the next screen.',
  },
  zh: {
    eyebrow: '申请信息',
    title: '填写申请信息',
    description: '请输入外国人金融安居服务所需的基本信息。',
    basicInfo: '基本信息',
    stayInfo: '停留信息',
    services: '所需服务',
    fullName: '英文姓名',
    birthDate: '出生日期',
    nationality: '国籍',
    arrivalDate: '入境日期',
    purpose: '停留目的',
    visaStatus: '签证类型',
    institution: '确认机构',
    continue: '确认填写内容',
    requiredHint: '每个申请都会包含此服务。',
    footer: '下一步可再次确认已填写的信息。',
  },
} satisfies Record<CustomerLanguage, Record<string, string>>;

export const playbookDetails = {
  student: {
    purpose: { ko: '유학', en: 'Study', zh: '留学' },
    visaStatus: { ko: 'D-2 유학', en: 'D-2 Student', zh: 'D-2 留学' },
    institution: { ko: '전북대학교', en: 'Jeonbuk National University', zh: '全北大学' },
  },
  foreign_worker: {
    purpose: { ko: '근로', en: 'Work', zh: '工作' },
    visaStatus: { ko: 'E-9 근로', en: 'E-9 Worker', zh: 'E-9 工作' },
    institution: { ko: '전북산업단지 협력 사업장', en: 'Jeonbuk industrial partner workplace', zh: '全北产业园合作工作单位' },
  },
} satisfies Record<PlaybookId, {
  readonly purpose: Record<CustomerLanguage, string>;
  readonly visaStatus: Record<CustomerLanguage, string>;
  readonly institution: Record<CustomerLanguage, string>;
}>;

export const serviceOptions = {
  student: [
    {
      id: 'limited_account',
      labels: { ko: '제한계좌 개설', en: 'Limited account opening', zh: '开立限制账户' },
      descriptions: {
        ko: '입국 초기 금융거래를 시작하기 위한 기본 계좌입니다.',
        en: 'Base account for initial banking after arrival.',
        zh: '入境初期开始金融交易所需的基本账户。',
      },
      required: true,
    },
    {
      id: 'tuition',
      labels: { ko: '등록금 납부 준비', en: 'Tuition payment preparation', zh: '学费缴纳准备' },
      descriptions: {
        ko: '등록금 고지서 확인 후 학교 납부 송금을 준비합니다.',
        en: 'Prepare tuition transfer after invoice confirmation.',
        zh: '确认学费通知单后准备向学校缴费。',
      },
    },
    {
      id: 'housing_deposit',
      labels: { ko: '주거 보증금 송금 준비', en: 'Housing deposit transfer', zh: '住房保证金汇款准备' },
      descriptions: {
        ko: '임대차 증빙 확인이 필요한 보증금 송금을 준비합니다.',
        en: 'Prepare a deposit transfer that may require lease evidence.',
        zh: '准备可能需要租赁证明的住房保证金汇款。',
      },
    },
  ],
  foreign_worker: [
    {
      id: 'limited_account',
      labels: { ko: '제한계좌 개설', en: 'Limited account opening', zh: '开立限制账户' },
      descriptions: {
        ko: '입국 초기 금융거래를 시작하기 위한 기본 계좌입니다.',
        en: 'Base account for initial banking after arrival.',
        zh: '入境初期开始金融交易所需的基本账户。',
      },
      required: true,
    },
    {
      id: 'salary_receipt',
      labels: { ko: '급여 수취 준비', en: 'Salary receipt preparation', zh: '工资收款准备' },
      descriptions: {
        ko: '급여 입금을 받을 계좌와 근무 정보를 함께 확인합니다.',
        en: 'Connect account setup with workplace salary receipt needs.',
        zh: '确认收取工资所需的账户和工作信息。',
      },
    },
    {
      id: 'monthly_rent',
      labels: { ko: '월세 송금 준비', en: 'Monthly rent transfer', zh: '月租汇款准备' },
      descriptions: {
        ko: '거주지와 임대인 정보를 바탕으로 월세 송금을 준비합니다.',
        en: 'Prepare rent transfers based on residence and landlord context.',
        zh: '根据居住地和房东信息准备月租汇款。',
      },
    },
  ],
} satisfies Record<PlaybookId, readonly ApplicationServiceOption[]>;

export function orderedApplicationTasks(playbookId: PlaybookId, tasks: readonly string[]) {
  return serviceOptions[playbookId]
    .map((service) => service.id)
    .filter((serviceId) => tasks.includes(serviceId));
}
