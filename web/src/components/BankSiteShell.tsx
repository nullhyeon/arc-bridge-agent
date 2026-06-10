import { Landmark, Menu, Search, ShieldCheck } from 'lucide-react';
import type { ReactNode } from 'react';

const primaryMenus = ['개인', '기업', '카드', '스마트금융', '금융상품'];
const bankingMenus = ['My뱅킹', '조회', '이체', '세금/공과금', '예금', '대출', '펀드', '외환', '신탁'];

export function BankSiteShell({
  children,
  activeMenu = 'My뱅킹',
  onHome,
}: {
  children: ReactNode;
  activeMenu?: string;
  onHome?: () => void;
}) {
  return (
    <div className="bank-site-shell">
      <header className="bank-site-header">
        <div className="bank-site-header-inner">
          <button className="bank-site-brand" type="button" onClick={onHome} aria-label="JB은행 홈">
            <Landmark size={25} aria-hidden="true" />
            <span>JB은행</span>
          </button>
          <nav className="bank-site-primary-nav" aria-label="JB은행 고객 구분">
            {primaryMenus.map((menu) => (
              <a className={menu === '개인' ? 'is-active' : undefined} href="#top" key={menu}>
                {menu}
              </a>
            ))}
          </nav>
          <div className="bank-site-actions" aria-label="JB은행 부가 메뉴">
            <button type="button">로그인</button>
            <button type="button">인증센터</button>
            <Search size={20} aria-hidden="true" />
            <Menu size={22} aria-hidden="true" />
          </div>
        </div>
      </header>
      <nav className="bank-site-blue-nav" aria-label="JB은행 주요 메뉴">
        <div className="bank-site-blue-nav-inner">
          {bankingMenus.map((menu) => (
            <a className={menu === activeMenu ? 'is-active' : undefined} href="#service" key={menu}>
              {menu}
            </a>
          ))}
          <span className="bank-site-trust-badge">
            <ShieldCheck size={16} aria-hidden="true" />
            보안접속
          </span>
        </div>
      </nav>
      <main className="bank-site-body" id="top">
        {children}
      </main>
    </div>
  );
}
