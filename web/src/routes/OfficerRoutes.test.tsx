import { render, screen, waitFor, within } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import App from '../App';
import type { OfficerTaskItem } from '../api/types';
import { FakeEventSource, resetFakeEventSources } from '../testUtils/fakeEventSource';

describe('OfficerRoutes', () => {
  beforeEach(() => {
    window.history.pushState({}, '', '/');
    resetFakeEventSources();
    vi.restoreAllMocks();
    vi.stubGlobal('EventSource', FakeEventSource);
  });

  it('keeps task totals visible when switching to the completed tab', async () => {
    window.history.pushState({}, '', '/officer?tab=completed');
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url === '/api/officer/tasks?status=all') {
        return {
          ok: true,
          json: async () => ({
            tasks: [
              ...officerTasks(13, 'pending'),
              ...officerTasks(49, 'completed'),
            ],
          }),
        };
      }
      return {
        ok: false,
        json: async () => ({ detail: `unexpected ${url}` }),
      };
    });
    vi.stubGlobal('fetch', fetchMock);

    render(<App />);

    expect(await screen.findByRole('tab', { name: /신규\s*13/ })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: /완료\s*49/ })).toBeInTheDocument();
    expect(metricValue('신규 업무')).toHaveTextContent('13');
    expect(metricValue('완료 업무')).toHaveTextContent('49');
    expect(await screen.findByText('완료 업무 1')).toBeInTheDocument();
    expect(screen.queryByText('신규 업무 1')).not.toBeInTheDocument();
    await waitFor(() => expect(fetchMock).toHaveBeenCalledWith(
      '/api/officer/tasks?status=all',
      expect.objectContaining({ method: 'GET' }),
    ));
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

function officerTasks(
  count: number,
  status: OfficerTaskItem['status'],
): readonly OfficerTaskItem[] {
  return Array.from({ length: count }, (_value, index) => officerTask(status, index + 1));
}

function officerTask(status: OfficerTaskItem['status'], index: number): OfficerTaskItem {
  const gateId = `${status}-gate-${index}`;
  return {
    business_id: `${status.toUpperCase()}-${index}`,
    case_id: `${status}-case-${index}`,
    customer_name: 'Lee Hana',
    gate_id: gateId,
    gate_type: 'transaction_exception_review',
    priority: 'high',
    received_at: '2026-06-10T14:22:00Z',
    review_reasons: ['담당자 확인 필요'],
    risk_signals: [],
    status,
    summary: '담당자 검토 업무입니다.',
    title: `${status === 'pending' ? '신규' : '완료'} 업무 ${index}`,
  };
}
