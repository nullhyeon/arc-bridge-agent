import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { customerLanguageStorageKey } from '../domain/language';
import { LanguageEntryPage } from './LanguageEntryPage';

describe('LanguageEntryPage', () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  it('shows Korean, English, and Chinese language choices', () => {
    render(<LanguageEntryPage initialLanguage="ko" onStart={vi.fn()} />);

    expect(screen.getByRole('heading', { name: '서비스 언어를 선택해 주세요' })).toBeInTheDocument();
    expect(screen.getByRole('radio', { name: '한국어' })).toBeChecked();
    expect(screen.getByRole('radio', { name: 'English' })).toBeInTheDocument();
    expect(screen.getByRole('radio', { name: '中文' })).toBeInTheDocument();
  });

  it('persists English and starts the customer service', async () => {
    const user = userEvent.setup();
    const onStart = vi.fn();
    render(<LanguageEntryPage initialLanguage="ko" onStart={onStart} />);

    await user.click(screen.getByRole('radio', { name: 'English' }));
    await user.click(screen.getByRole('button', { name: 'Start' }));

    expect(window.localStorage.getItem(customerLanguageStorageKey)).toBe('en');
    expect(onStart).toHaveBeenCalledWith('en');
  });

  it('persists Chinese and starts the customer service', async () => {
    const user = userEvent.setup();
    const onStart = vi.fn();
    render(<LanguageEntryPage initialLanguage="ko" onStart={onStart} />);

    await user.click(screen.getByRole('radio', { name: '中文' }));
    await user.click(screen.getByRole('button', { name: '开始' }));

    expect(window.localStorage.getItem(customerLanguageStorageKey)).toBe('zh');
    expect(onStart).toHaveBeenCalledWith('zh');
  });
});
