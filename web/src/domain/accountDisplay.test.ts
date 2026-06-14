import { describe, expect, it } from 'vitest';
import { displayAccountNumber, maskedAccountNumber } from './accountDisplay';

describe('accountDisplay', () => {
  it('keeps masked and full display account numbers separate', () => {
    expect(maskedAccountNumber('acct-limited-1')).toContain('**');
    expect(displayAccountNumber('acct-limited-1')).toMatch(/^1002-\d{3}-\d{6}$/);
    expect(displayAccountNumber('acct-limited-1')).not.toContain('acct-limited-1');
    expect(displayAccountNumber('acct-limited-1')).not.toContain('**');
  });

  it('returns stable display numbers for the same internal account id', () => {
    expect(displayAccountNumber('acct-limited-1')).toBe(displayAccountNumber('acct-limited-1'));
    expect(displayAccountNumber('acct-standard-1')).not.toBe(displayAccountNumber('acct-limited-1'));
  });
});
