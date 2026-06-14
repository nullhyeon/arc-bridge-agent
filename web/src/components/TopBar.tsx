import { Landmark, ShieldCheck } from 'lucide-react';
import type { PlaybookId } from '../api/types';
import type { CustomerLanguage } from '../domain/language';
import { playbooks } from '../domain/playbooks';
import { StatusBadge } from './StatusBadge';

const topBarCopy = {
  ko: {
    title: '외국인 금융정착 진행',
    description: '신청 정보와 계좌 상태를 확인합니다',
    serviceType: '서비스 유형',
    casePending: '신청 전',
    casePrefix: '접수',
    noAccount: '계좌 없음',
    limited: '제한계좌',
    standard: '일반계좌',
  },
  en: {
    title: 'Foreign resident banking',
    description: 'Check your application and account status',
    serviceType: 'Service type',
    casePending: 'Not submitted',
    casePrefix: 'Case',
    noAccount: 'No account',
    limited: 'Limited account',
    standard: 'Standard account',
  },
  zh: {
    title: '外国人金融安居',
    description: '查看申请信息和账户状态',
    serviceType: '服务类型',
    casePending: '未申请',
    casePrefix: '受理',
    noAccount: '无账户',
    limited: '限制账户',
    standard: '普通账户',
  },
} satisfies Record<CustomerLanguage, Record<string, string>>;

export function TopBar({
  playbookId,
  onPlaybookChange,
  caseId,
  accountStatus,
  language = 'ko',
}: {
  playbookId: PlaybookId;
  onPlaybookChange: (playbookId: PlaybookId) => void;
  caseId?: string;
  accountStatus: 'none' | 'limited' | 'standard';
  language?: CustomerLanguage;
}) {
  const copy = topBarCopy[language];

  return (
    <header className="top-bar">
      <div className="brand-lockup">
        <Landmark size={22} aria-hidden="true" />
        <div>
          <strong>{copy.title}</strong>
          <span>{copy.description}</span>
        </div>
      </div>
      <label className="playbook-selector">
        <span>{copy.serviceType}</span>
        <select
          value={playbookId}
          onChange={(event) => {
            if (isPlaybookId(event.target.value)) {
              onPlaybookChange(event.target.value);
            }
          }}
        >
          {Object.values(playbooks).map((playbook) => (
            <option key={playbook.id} value={playbook.id}>
              {playbook.label}
            </option>
          ))}
        </select>
      </label>
      <div className="top-status">
        <StatusBadge tone={caseId ? 'info' : 'neutral'} label={caseId ? `${copy.casePrefix} ${caseId.slice(-8)}` : copy.casePending} />
        <StatusBadge
          tone={accountStatus === 'standard' ? 'success' : accountStatus === 'limited' ? 'review' : 'neutral'}
          label={accountStatus === 'standard' ? copy.standard : accountStatus === 'limited' ? copy.limited : copy.noAccount}
        />
        <ShieldCheck size={18} aria-hidden="true" />
      </div>
    </header>
  );
}

function isPlaybookId(value: string): value is PlaybookId {
  return value in playbooks;
}
