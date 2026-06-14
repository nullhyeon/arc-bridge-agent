import { act, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { ProgressList } from './ProgressList';

describe('ProgressList', () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it('renders parse and agent as prominent sequential process meters', () => {
    render(
      <ProgressList
        items={[
          { id: 'upload', label: '파일 업로드', status: 'done' },
          { id: 'parse', label: '서류 내용 확인', status: 'running' },
          { id: 'agent', label: '누락 여부 확인', status: 'pending' },
        ]}
      />,
    );

    expect(screen.getByRole('region', { name: '서류 확인 진행' })).toBeInTheDocument();
    expect(screen.getByText('서류 확인 진행')).toBeInTheDocument();
    expect(screen.getByText('서류 선택 완료')).toBeInTheDocument();

    expect(screen.getByText('1단계')).toBeInTheDocument();
    const parseProgress = screen.getByRole('progressbar', { name: '서류 내용 확인 진행률' });
    expect(parseProgress).toHaveAttribute('aria-valuenow', '0');
    expect(screen.getByText('제출한 서류에서 이름, 체류 목적, 주소 정보를 확인하는 중')).toBeInTheDocument();
    expect(screen.queryByText(/데모 진행/)).not.toBeInTheDocument();
    expect(screen.queryByText(/LlamaParse|Agent Graph|Rule|Policy RAG|Human Gate/)).not.toBeInTheDocument();

    act(() => {
      vi.advanceTimersByTime(5_000);
    });
    expect(parseProgress).toHaveAttribute('aria-valuenow', '50');

    act(() => {
      vi.advanceTimersByTime(5_000);
    });
    expect(parseProgress).toHaveAttribute('aria-valuenow', '100');

    expect(screen.getByText('2단계')).toBeInTheDocument();
    expect(screen.getByRole('progressbar', { name: '누락 여부 확인 진행률' })).toHaveAttribute('aria-valuenow', '0');
    expect(screen.getByText('서류 내용 확인 후 진행 예정')).toBeInTheDocument();
  });

  it('shows parse complete before agent starts running', () => {
    render(
      <ProgressList
        items={[
          { id: 'upload', label: '파일 업로드', status: 'done' },
          { id: 'parse', label: '서류 내용 확인', status: 'pending' },
          { id: 'agent', label: '누락 여부 확인', status: 'running' },
        ]}
      />,
    );

    expect(screen.getByRole('progressbar', { name: '서류 내용 확인 진행률' })).toHaveAttribute('aria-valuenow', '100');
    expect(screen.getByText('서류 내용 확인 완료')).toBeInTheDocument();
    const agentProgress = screen.getByRole('progressbar', { name: '누락 여부 확인 진행률' });
    expect(agentProgress).toHaveAttribute('aria-valuenow', '0');
    expect(screen.getByText('필수 서류와 신청 목적이 빠짐없이 제출됐는지 확인하는 중')).toBeInTheDocument();

    act(() => {
      vi.advanceTimersByTime(2_500);
    });
    expect(agentProgress).toHaveAttribute('aria-valuenow', '50');

    act(() => {
      vi.advanceTimersByTime(2_500);
    });
    expect(agentProgress).toHaveAttribute('aria-valuenow', '100');
  });
});
