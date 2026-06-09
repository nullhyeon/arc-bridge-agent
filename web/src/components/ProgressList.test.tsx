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
          { id: 'parse', label: '문서 파싱', status: 'running' },
          { id: 'agent', label: 'Agent 실행', status: 'pending' },
        ]}
      />,
    );

    expect(screen.getByRole('region', { name: '문서 런타임' })).toBeInTheDocument();
    expect(screen.getByText('문서 파싱 및 Agent 실행')).toBeInTheDocument();
    expect(screen.getByText('파일 준비 완료')).toBeInTheDocument();

    expect(screen.getByText('LlamaParse')).toBeInTheDocument();
    const parseProgress = screen.getByRole('progressbar', { name: '문서 파싱 진행률' });
    expect(parseProgress).toHaveAttribute('aria-valuenow', '0');
    expect(screen.getByText('문서에서 구조화 필드를 추출하는 중')).toBeInTheDocument();
    expect(screen.queryByText(/데모 진행/)).not.toBeInTheDocument();

    act(() => {
      vi.advanceTimersByTime(5_000);
    });
    expect(parseProgress).toHaveAttribute('aria-valuenow', '50');

    act(() => {
      vi.advanceTimersByTime(5_000);
    });
    expect(parseProgress).toHaveAttribute('aria-valuenow', '100');

    expect(screen.getByText('Agent Graph')).toBeInTheDocument();
    expect(screen.getByRole('progressbar', { name: 'Agent 실행 진행률' })).toHaveAttribute('aria-valuenow', '0');
    expect(screen.getByText('문서 파싱 완료 후 실행 대기')).toBeInTheDocument();
  });

  it('shows parse complete before agent starts running', () => {
    render(
      <ProgressList
        items={[
          { id: 'upload', label: '파일 업로드', status: 'done' },
          { id: 'parse', label: '문서 파싱', status: 'pending' },
          { id: 'agent', label: 'Agent 실행', status: 'running' },
        ]}
      />,
    );

    expect(screen.getByRole('progressbar', { name: '문서 파싱 진행률' })).toHaveAttribute('aria-valuenow', '100');
    expect(screen.getByText('파싱 완료')).toBeInTheDocument();
    const agentProgress = screen.getByRole('progressbar', { name: 'Agent 실행 진행률' });
    expect(agentProgress).toHaveAttribute('aria-valuenow', '0');
    expect(screen.getByText('Rule, Policy RAG, Human Gate 점검 실행 중')).toBeInTheDocument();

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
