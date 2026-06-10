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

const quickServices = [
  { label: '전계좌조회', description: '보유 계좌와 잔액 확인', icon: WalletCards },
  { label: '즉시이체', description: '자주 쓰는 계좌로 송금', icon: Send },
  { label: '자동이체등록', description: '정기 납부 일정 관리', icon: RefreshCw },
  { label: '지로납부', description: '공과금과 생활요금 납부', icon: ReceiptText },
  { label: '예금신규', description: '목적별 예금 상품 가입', icon: Landmark },
];

export function ServiceHubPage({ onStartRuntime }: { onStartRuntime: () => void }) {
  return (
    <section className="service-hub" id="service">
      <div className="service-hero">
        <div className="service-hero-copy">
          <span className="service-kicker">개인 금융 서비스</span>
          <h1>누구에게나 쉬운 금융, JB은행과 함께</h1>
          <p>계좌조회, 이체, 공과금 납부부터 외국인 고객의 정착금융까지 한 화면에서 시작합니다.</p>
        </div>
        <div className="service-hero-panel" aria-label="오늘의 추천 서비스">
          <span>추천</span>
          <strong>외국인 고객 금융정착</strong>
          <p>입국 초기 서류 확인, 제한계좌 발급, 송금 사전 확인, 일반계좌 전환까지 이어지는 통합 서비스입니다.</p>
        </div>
      </div>

      <div className="service-quick-grid" aria-label="주요 서비스">
        {quickServices.map((service) => {
          const Icon = service.icon;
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
          <strong>외국인 금융정착</strong>
          <span>서류 확인부터 계좌 전환까지</span>
          <em>
            서비스 시작
            <ArrowRight size={15} aria-hidden="true" />
          </em>
        </button>
      </div>

      <div className="service-info-grid">
        <article>
          <Building2 size={34} aria-hidden="true" />
          <div>
            <h2>정착금융 서비스</h2>
            <p>유학생과 외국인 근로자가 입국 후 필요한 은행 업무를 단계별로 진행할 수 있습니다.</p>
          </div>
        </article>
        <article>
          <BadgeCheck size={34} aria-hidden="true" />
          <div>
            <h2>담당자 검토 연계</h2>
            <p>문서, 정책 근거, Rule 결과를 담당자 화면에서 함께 확인하도록 구성된 데모입니다.</p>
          </div>
        </article>
      </div>
    </section>
  );
}
