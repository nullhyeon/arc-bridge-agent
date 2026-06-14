import {
  ArrowRight,
  BadgeCheck,
  Building2,
  Globe2,
  Landmark,
  ReceiptText,
  RefreshCw,
  Send,
  WalletCards,
} from 'lucide-react';
import type { CustomerLanguage } from '../domain/language';

const quickServiceIcons = [WalletCards, Send, RefreshCw, ReceiptText, Landmark] as const;

const serviceHubCopy = {
  ko: {
    kicker: '개인 금융 서비스',
    title: '누구에게나 쉬운 금융, JB은행과 함께',
    description: '계좌조회, 이체, 공과금 납부부터 외국인 고객의 정착금융까지 한 화면에서 시작합니다.',
    recommendation: '추천',
    recommendationTitle: '외국인 고객 금융정착',
    recommendationBody: '입국 초기 서류 확인, 제한계좌 발급, 송금 사전 확인, 일반계좌 전환까지 이어지는 통합 서비스입니다.',
    primaryCardTitle: '외국인 금융정착',
    primaryCardBody: '서류 확인부터 계좌 전환까지',
    primaryCardAction: '서비스 시작',
    settlementTitle: '정착금융 서비스',
    settlementBody: '유학생과 외국인 근로자가 입국 후 필요한 은행 업무를 단계별로 진행할 수 있습니다.',
    officerTitle: '담당자 검토 연계',
    officerBody: '문서, 정책 근거, Rule 결과를 담당자 화면에서 함께 확인하도록 구성된 데모입니다.',
    quickServices: [
      { label: '전계좌조회', description: '보유 계좌와 잔액 확인' },
      { label: '즉시이체', description: '자주 쓰는 계좌로 송금' },
      { label: '자동이체등록', description: '정기 납부 일정 관리' },
      { label: '지로납부', description: '공과금과 생활요금 납부' },
      { label: '예금신규', description: '목적별 예금 상품 가입' },
    ],
  },
  en: {
    kicker: 'Personal Banking Service',
    title: 'Easy banking for everyone, with JB Bank',
    description: 'Start account lookup, transfers, payments, and foreign resident settlement banking from one place.',
    recommendation: 'Recommended',
    recommendationTitle: 'Foreign Resident Banking',
    recommendationBody: 'A guided service for arrival documents, limited accounts, transfer checks, and standard account conversion.',
    primaryCardTitle: 'Foreign Resident Banking',
    primaryCardBody: 'From document check to account conversion',
    primaryCardAction: 'Start service',
    settlementTitle: 'Settlement banking',
    settlementBody: 'International students and foreign workers can proceed through the banking tasks they need after arrival.',
    officerTitle: 'Review support',
    officerBody: 'When confirmation is needed, submitted documents and review context are sent to a bank officer.',
    quickServices: [
      { label: 'All accounts', description: 'View balances and accounts' },
      { label: 'Transfer', description: 'Send money to saved accounts' },
      { label: 'Auto transfer', description: 'Manage scheduled payments' },
      { label: 'Bill payment', description: 'Pay utilities and bills' },
      { label: 'New deposit', description: 'Open purpose-based deposits' },
    ],
  },
  zh: {
    kicker: '个人金融服务',
    title: '人人都能轻松使用的金融服务，尽在 JB银行',
    description: '从账户查询、转账、缴费，到外国客户金融安居服务，都可以从这里开始。',
    recommendation: '推荐',
    recommendationTitle: '外国客户金融安居',
    recommendationBody: '连续办理入境初期资料确认、限制账户开立、汇款确认以及普通账户转换。',
    primaryCardTitle: '外国人金融安居',
    primaryCardBody: '从资料确认到账户转换',
    primaryCardAction: '开始服务',
    settlementTitle: '金融安居服务',
    settlementBody: '留学生和外国劳动者入境后所需的银行业务，可按步骤办理。',
    officerTitle: '柜员审核连接',
    officerBody: '需要确认时，提交资料和审核上下文会传递给银行柜员。',
    quickServices: [
      { label: '全部账户', description: '查看账户和余额' },
      { label: '即时转账', description: '向常用账户汇款' },
      { label: '自动转账', description: '管理定期付款' },
      { label: '账单缴纳', description: '缴纳公共费用' },
      { label: '新存款', description: '开立目的型存款' },
    ],
  },
} satisfies Record<CustomerLanguage, {
  kicker: string;
  title: string;
  description: string;
  recommendation: string;
  recommendationTitle: string;
  recommendationBody: string;
  primaryCardTitle: string;
  primaryCardBody: string;
  primaryCardAction: string;
  settlementTitle: string;
  settlementBody: string;
  officerTitle: string;
  officerBody: string;
  quickServices: readonly { label: string; description: string }[];
}>;

export function ServiceHubPage({
  language,
  onStartRuntime,
}: {
  language: CustomerLanguage;
  onStartRuntime: () => void;
}) {
  const copy = serviceHubCopy[language];

  return (
    <section className="service-hub" id="service">
      <div className="service-hero">
        <div className="service-hero-copy">
          <span className="service-kicker">{copy.kicker}</span>
          <h1>{copy.title}</h1>
          <p>{copy.description}</p>
        </div>
        <div className="service-hero-panel" aria-label="오늘의 추천 서비스">
          <span>{copy.recommendation}</span>
          <strong>{copy.recommendationTitle}</strong>
          <p>{copy.recommendationBody}</p>
        </div>
      </div>

      <div className="service-quick-grid" aria-label="주요 서비스">
        {copy.quickServices.map((service, index) => {
          const Icon = quickServiceIcons[index] ?? WalletCards;
          return (
            <button className="service-card" type="button" key={service.label}>
              <Icon size={31} aria-hidden="true" />
              <strong>{service.label}</strong>
              <span>{service.description}</span>
            </button>
          );
        })}
        <button className="service-card service-card--primary" type="button" onClick={onStartRuntime}>
          <Globe2 size={32} aria-hidden="true" />
          <strong>{copy.primaryCardTitle}</strong>
          <span>{copy.primaryCardBody}</span>
          <em>
            {copy.primaryCardAction}
            <ArrowRight size={15} aria-hidden="true" />
          </em>
        </button>
      </div>

      <div className="service-info-grid">
        <article>
          <Building2 size={34} aria-hidden="true" />
          <div>
            <h2>{copy.settlementTitle}</h2>
            <p>{copy.settlementBody}</p>
          </div>
        </article>
        <article>
          <BadgeCheck size={34} aria-hidden="true" />
          <div>
            <h2>{copy.officerTitle}</h2>
            <p>{copy.officerBody}</p>
          </div>
        </article>
      </div>
    </section>
  );
}
