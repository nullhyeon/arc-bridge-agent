import { act, renderHook } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { useToastMessages } from './useToastMessages';

describe('useToastMessages', () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it('removes a toast three seconds after it is shown', () => {
    const { result } = renderHook(() => useToastMessages());

    act(() => {
      result.current.showToast('계좌 상태가 업데이트되었습니다.');
    });

    expect(result.current.messages.map((message) => message.text)).toEqual(['계좌 상태가 업데이트되었습니다.']);

    act(() => {
      vi.advanceTimersByTime(2_999);
    });

    expect(result.current.messages.map((message) => message.text)).toEqual(['계좌 상태가 업데이트되었습니다.']);

    act(() => {
      vi.advanceTimersByTime(1);
    });

    expect(result.current.messages).toEqual([]);
  });
});
