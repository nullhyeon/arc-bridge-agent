import { beforeEach, describe, expect, it } from 'vitest';
import {
  customerLanguageFromStorage,
  saveCustomerLanguage,
  supportedCustomerLanguages,
  t,
} from './language';

describe('customer language model', () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  it('restores Korean when storage is empty or invalid', () => {
    expect(customerLanguageFromStorage()).toBe('ko');

    window.localStorage.setItem('arc-bridge-customer-language', 'fr');

    expect(customerLanguageFromStorage()).toBe('ko');
  });

  it('saves and restores a supported customer language', () => {
    saveCustomerLanguage('en');

    expect(window.localStorage.getItem('arc-bridge-customer-language')).toBe('en');
    expect(customerLanguageFromStorage()).toBe('en');
  });

  it('keeps the supported language metadata ordered for the entry screen', () => {
    expect(supportedCustomerLanguages).toEqual([
      { code: 'ko', label: '한국어', startLabel: '시작하기' },
      { code: 'en', label: 'English', startLabel: 'Start' },
      { code: 'zh', label: '中文', startLabel: '开始' },
    ]);
  });

  it('falls back to Korean when a dictionary key is missing', () => {
    expect(t('en', 'languageEntry.title')).toBe('Choose your service language');
    expect(t('zh', 'missing.key')).toBe('missing.key');
  });
});
