import type { CustomerLanguage } from './language';

export function maskedAccountNumber(accountId: string) {
  const seed = stableAccountSeed(accountId);
  const middle = String((seed * 37) % 10_000).padStart(4, '0');
  const tail = String((seed * 97) % 10_000).padStart(4, '0');
  return `1002-${middle.slice(0, 2)}**-${tail}`;
}

export function displayAccountNumber(accountId: string) {
  const seed = stableAccountSeed(accountId);
  const branch = String((seed * 13) % 1_000).padStart(3, '0');
  const serial = String((seed * 97_531) % 1_000_000).padStart(6, '0');
  return `1002-${branch}-${serial}`;
}

export function accountStateLabel(accountStatus: 'limited' | 'standard', language: CustomerLanguage = 'ko') {
  if (accountStatus === 'standard') {
    if (language === 'en') return 'Standard account active';
    if (language === 'zh') return '普通账户已启用';
    return '일반계좌 전환 완료';
  }
  if (language === 'en') return 'Limited account active';
  if (language === 'zh') return '正在使用限制账户';
  return '한도제한계좌 이용 중';
}

function stableAccountSeed(value: string) {
  return Array.from(value).reduce((sum, character) => sum + character.charCodeAt(0), 0);
}
