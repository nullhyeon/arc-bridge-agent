import type { ApplicantSummary, PlaybookId } from '../api/types';
import type { CustomerLanguage } from './language';
import { playbooks } from './playbooks';

export interface CustomerApplicationField {
  label: string;
  value: string;
}

export interface CustomerApplicationService {
  label: string;
  value: string;
}

export interface CustomerApplicationDisplay {
  eyebrow: string;
  title: string;
  description: string;
  basicInfoTitle: string;
  stayInfoTitle: string;
  servicesTitle: string;
  submitLabel: string;
  basicInfo: CustomerApplicationField[];
  stayInfo: CustomerApplicationField[];
  services: CustomerApplicationService[];
  purpose: string;
}

const applicationCopy = {
  ko: {
    eyebrow: '신청 정보',
    title: '신청 정보 확인',
    description: '입력된 정보와 필요한 서비스를 확인한 뒤 신청을 시작합니다.',
    basicInfoTitle: '기본 정보',
    stayInfoTitle: '체류 정보',
    servicesTitle: '필요한 서비스',
    fullName: '영문 이름',
    birthDate: '생년월일',
    nationality: '국적',
    purpose: '체류 목적',
    visaStatus: '체류 자격',
    arrivalDate: '입국일',
    school: '학교',
    employment: '고용 정보',
    submit: '신청 시작',
    unknownService: '선택 서비스 확인',
  },
  en: {
    eyebrow: 'Application details',
    title: 'Review application information',
    description: 'Review your information and requested services before starting.',
    basicInfoTitle: 'Basic information',
    stayInfoTitle: 'Stay information',
    servicesTitle: 'Needed services',
    fullName: 'English name',
    birthDate: 'Date of birth',
    nationality: 'Nationality',
    purpose: 'Purpose of stay',
    visaStatus: 'Visa status',
    arrivalDate: 'Arrival date',
    school: 'School',
    employment: 'Employment information',
    submit: 'Start application',
    unknownService: 'Selected service',
  },
  zh: {
    eyebrow: '申请信息',
    title: '确认申请信息',
    description: '请确认信息和需要的服务后开始申请。',
    basicInfoTitle: '基本信息',
    stayInfoTitle: '停留信息',
    servicesTitle: '所需服务',
    fullName: '英文姓名',
    birthDate: '出生日期',
    nationality: '国籍',
    purpose: '停留目的',
    visaStatus: '签证类型',
    arrivalDate: '入境日期',
    school: '学校',
    employment: '雇佣信息',
    submit: '开始申请',
    unknownService: '已选服务',
  },
} satisfies Record<CustomerLanguage, Record<string, string>>;

const nationalityLabels = {
  ko: {
    China: '중국',
    Philippines: '필리핀',
  },
  en: {
    China: 'China',
    Philippines: 'Philippines',
  },
  zh: {
    China: '中国',
    Philippines: '菲律宾',
  },
} satisfies Record<CustomerLanguage, Record<string, string>>;

const purposeLabels = {
  ko: {
    study: '유학',
    work: '근로',
  },
  en: {
    study: 'Study',
    work: 'Work',
  },
  zh: {
    study: '留学',
    work: '工作',
  },
} satisfies Record<CustomerLanguage, Record<string, string>>;

const serviceLabels: Record<CustomerLanguage, Record<string, string>> = {
  ko: {
    limited_account: '제한계좌 개설',
    housing_deposit: '주거 보증금 송금 준비',
    tuition: '등록금 납부 준비',
    salary_receipt: '급여 수취 준비',
    monthly_rent: '월세 송금 준비',
  },
  en: {
    limited_account: 'Limited account opening',
    housing_deposit: 'Housing deposit transfer',
    tuition: 'Tuition payment preparation',
    salary_receipt: 'Salary receipt preparation',
    monthly_rent: 'Monthly rent transfer',
  },
  zh: {
    limited_account: '开立限制账户',
    housing_deposit: '住房保证金汇款准备',
    tuition: '学费缴纳准备',
    salary_receipt: '工资收款准备',
    monthly_rent: '月租汇款准备',
  },
};

const playbookStayDetails = {
  student: {
    visaStatus: { ko: 'D-2 유학', en: 'D-2 Student', zh: 'D-2 留学' },
    institutionLabelKey: 'school',
    institution: { ko: '전북대학교', en: 'Jeonbuk National University', zh: '全北大学' },
  },
  foreign_worker: {
    visaStatus: { ko: 'E-9 근로', en: 'E-9 Worker', zh: 'E-9 工作' },
    institutionLabelKey: 'employment',
    institution: { ko: '전북산업단지 협력 사업장', en: 'Jeonbuk industrial partner workplace', zh: '全北产业园合作工作单位' },
  },
} satisfies Record<PlaybookId, {
  visaStatus: Record<CustomerLanguage, string>;
  institutionLabelKey: 'school' | 'employment';
  institution: Record<CustomerLanguage, string>;
}>;

export function customerApplicationDisplayFor(
  playbookId: PlaybookId,
  applicant: ApplicantSummary,
  language: CustomerLanguage = 'ko',
): CustomerApplicationDisplay {
  const copy = applicationCopy[language];
  const stayDetails = playbookStayDetails[playbookId];

  return {
    eyebrow: copy.eyebrow,
    title: copy.title,
    description: copy.description,
    basicInfoTitle: copy.basicInfoTitle,
    stayInfoTitle: copy.stayInfoTitle,
    servicesTitle: copy.servicesTitle,
    submitLabel: copy.submit,
    purpose: playbooks[playbookId].purpose,
    basicInfo: [
      { label: copy.fullName, value: applicant.full_name },
      { label: copy.birthDate, value: formatDate(applicant.birth_date) },
      { label: copy.nationality, value: labelFromMap(nationalityLabels[language], applicant.nationality) },
    ],
    stayInfo: [
      { label: copy.purpose, value: labelFromMap(purposeLabels[language], applicant.self_declared_purpose) },
      { label: copy.visaStatus, value: stayDetails.visaStatus[language] },
      { label: copy.arrivalDate, value: formatDate(applicant.arrival_date) },
      { label: copy[stayDetails.institutionLabelKey], value: stayDetails.institution[language] },
    ],
    services: orderedServiceTasks(playbookId, applicant.requested_financial_tasks).map((task) => {
      const label = serviceLabels[language][task];
      if (!label) return { label: copy.unknownService, value: task };
      return { label, value: label };
    }),
  };
}

function orderedServiceTasks(playbookId: PlaybookId, tasks: string[]) {
  const preferredOrder: Record<PlaybookId, string[]> = {
    student: ['limited_account', 'tuition', 'housing_deposit'],
    foreign_worker: ['limited_account', 'salary_receipt', 'monthly_rent'],
  };
  const order = preferredOrder[playbookId];
  return [...tasks].sort((left, right) => {
    const leftIndex = order.indexOf(left);
    const rightIndex = order.indexOf(right);
    if (leftIndex === -1 && rightIndex === -1) return 0;
    if (leftIndex === -1) return 1;
    if (rightIndex === -1) return -1;
    return leftIndex - rightIndex;
  });
}

function formatDate(value: string) {
  const [year, month, day] = value.split('-');
  if (!year || !month || !day) return value;
  return `${year}.${month}.${day}`;
}

function labelFromMap(labels: Record<string, string>, value: string) {
  return labels[value] ?? value;
}
