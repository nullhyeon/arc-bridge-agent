import { render, screen, within } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import type { OfficerTaskItem } from '../api/types';
import { OfficerTaskQueue } from './OfficerTaskQueue';

const pendingTask = officerTask({
  gate_id: 'gate-pending-1',
  status: 'pending',
  title: '온보딩 심사',
});

const completedTask = officerTask({
  gate_id: 'gate-completed-1',
  status: 'completed',
  title: '일반계좌 전환',
});

describe('OfficerTaskQueue', () => {
  it('shows pending and completed totals regardless of the active tab', () => {
    render(
      <OfficerTaskQueue
        activeTab="pending"
        isLoading={false}
        onOpenTask={vi.fn()}
        onRefresh={vi.fn()}
        onSelectTab={vi.fn()}
        taskCounts={{ pending: 13, hold: 0, completed: 49 }}
        tasks={[pendingTask]}
      />,
    );

    expect(screen.getByRole('tab', { name: /신규\s*13/ })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: /완료\s*49/ })).toBeInTheDocument();
    expect(metricValue('신규 업무')).toHaveTextContent('13');
    expect(metricValue('완료 업무')).toHaveTextContent('49');
  });

  it('keeps pending totals visible when the completed tab is active', () => {
    render(
      <OfficerTaskQueue
        activeTab="completed"
        isLoading={false}
        onOpenTask={vi.fn()}
        onRefresh={vi.fn()}
        onSelectTab={vi.fn()}
        taskCounts={{ pending: 13, hold: 0, completed: 49 }}
        tasks={[completedTask]}
      />,
    );

    expect(screen.getByRole('tab', { name: /신규\s*13/ })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: /완료\s*49/ })).toBeInTheDocument();
    expect(metricValue('신규 업무')).toHaveTextContent('13');
    expect(metricValue('완료 업무')).toHaveTextContent('49');
  });
});

function metricValue(label: string): HTMLElement {
  const metrics = within(screen.getByLabelText('업무 요약'));
  const metric = metrics.getByText(label).closest('div');
  if (metric === null) {
    throw new Error(`Missing metric: ${label}`);
  }
  return metric;
}

function officerTask(overrides: Pick<OfficerTaskItem, 'gate_id' | 'status' | 'title'>): OfficerTaskItem {
  return {
    business_id: overrides.gate_id,
    case_id: `case-${overrides.gate_id}`,
    customer_name: 'Lee Hana',
    gate_id: overrides.gate_id,
    gate_type: 'onboarding_officer_decision',
    priority: 'high',
    received_at: '2026-06-10T14:22:00Z',
    review_reasons: ['담당자 확인 필요'],
    risk_signals: [],
    status: overrides.status,
    summary: '담당자 검토 업무입니다.',
    title: overrides.title,
  };
}
