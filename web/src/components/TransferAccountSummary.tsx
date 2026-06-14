import type { BankingAccountResponse } from '../api/types';
import { accountStateLabel, displayAccountNumber } from '../domain/accountDisplay';
import type { CustomerLanguage } from '../domain/language';
import { formatMoney } from './transferSlideOverHelpers';
import type { TransferCopy } from './transferSlideOverCopy';

export function TransferAccountSummary({
  account,
  accountStatus,
  copy,
  language,
}: {
  account: BankingAccountResponse;
  accountStatus: 'limited' | 'standard';
  copy: TransferCopy;
  language: CustomerLanguage;
}) {
  return (
    <section className="transfer-account-summary">
      <span>{copy.withdrawAccount}</span>
      <strong>{accountStateLabel(accountStatus, language)}</strong>
      <p>{displayAccountNumber(account.account_id)}</p>
      <small>{copy.balance} {formatMoney(account.balance, account.currency)}</small>
    </section>
  );
}
