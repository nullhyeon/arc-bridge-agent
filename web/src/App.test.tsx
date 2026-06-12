import { act, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import App from './App';
import { FakeEventSource, resetFakeEventSources } from './testUtils/fakeEventSource';

describe('App', () => {
  beforeEach(() => {
    window.history.pushState({}, '', '/');
    window.localStorage.clear();
    resetFakeEventSources();
    vi.restoreAllMocks();
    vi.stubGlobal('EventSource', FakeEventSource);
  });

  it('starts from a JB은행 service hub instead of the runtime journey', () => {
    render(<App />);

    expect(screen.getByText('JB은행')).toBeInTheDocument();
    expect(screen.getByRole('navigation', { name: 'JB은행 주요 메뉴' })).toHaveTextContent('My뱅킹');
    expect(screen.getByRole('button', { name: /외국인 금융정착/ })).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: '고객정보' })).not.toBeInTheDocument();
    expect(screen.queryByLabelText('Case journey')).not.toBeInTheDocument();
    expect(screen.queryByText('전북은행 Agent Runtime')).not.toBeInTheDocument();
  });

  it('enters the runtime journey from the foreign settlement service card', async () => {
    const user = userEvent.setup();
    render(<App />);

    await user.click(screen.getByRole('button', { name: /외국인 금융정착/ }));

    expect(screen.getByText('개인 > My뱅킹 > 외국인 금융정착')).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: '외국인 금융정착' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: '고객정보' })).toBeInTheDocument();
    expect(screen.getByLabelText('Case journey')).toBeInTheDocument();
    expect(screen.queryByText('전북은행 Agent Runtime')).not.toBeInTheDocument();
  });

  it('renders the officer inbox route without the customer journey rail', async () => {
    window.history.pushState({}, '', '/officer');
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({
        tasks: [
          {
            case_id: 'case-1',
            gate_id: 'gate-1',
            gate_type: 'transaction_exception_review',
            status: 'pending',
            title: '송금 사전심사',
            customer_name: 'Lee Hana',
            business_id: 'TX-007',
            received_at: '2026-06-10T14:22:00Z',
            priority: 'high',
            summary: '요청 송금액 8,000,000 KRW는 제한계좌 한도를 초과합니다.',
            review_reasons: ['송금 금액이 일일 한도를 초과했습니다.'],
            risk_signals: ['LIMIT_EXCEEDED'],
          },
        ],
      }),
    }));

    render(<App />);

    expect(await screen.findByRole('heading', { name: '담당자 업무함' })).toBeInTheDocument();
    expect(await screen.findByRole('heading', { name: '송금 사전심사' })).toBeInTheDocument();
    expect(screen.queryByLabelText('Case journey')).not.toBeInTheDocument();
  });

  it('refreshes the officer inbox from realtime events without pressing refresh', async () => {
    window.history.pushState({}, '', '/officer');
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({ tasks: [] }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          tasks: [
            {
              case_id: 'case-1',
              gate_id: 'gate-1',
              gate_type: 'transaction_exception_review',
              status: 'pending',
              title: '송금 사전심사',
              customer_name: 'Lee Hana',
              business_id: 'TX-007',
              received_at: '2026-06-10T14:22:00Z',
              priority: 'high',
              summary: '요청 송금액 8,000,000 KRW는 제한계좌 한도를 초과합니다.',
              review_reasons: ['송금 금액이 일일 한도를 초과했습니다.'],
              risk_signals: ['LIMIT_EXCEEDED'],
            },
          ],
        }),
      });
    vi.stubGlobal('fetch', fetchMock);

    render(<App />);

    expect(await screen.findByText('표시할 업무가 없습니다.')).toBeInTheDocument();
    expect(FakeEventSource.instances[0].url).toBe('/api/events/officer');

    act(() => {
      FakeEventSource.instances[0].emit('officer_task_created', {
        event_id: 'event-1',
        event_type: 'officer_task_created',
        scope: 'officer',
        case_id: 'case-1',
        gate_id: 'gate-1',
        created_at: '2026-06-12T00:00:00+00:00',
      });
    });

    expect(await screen.findByRole('heading', { name: '송금 사전심사' })).toBeInTheDocument();
    expect(screen.getByText('새 담당자 검토 업무가 도착했습니다.')).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it('refreshes the customer waiting screen from realtime events without polling', async () => {
    window.history.pushState({}, '', '/customer/cases/case-1');
    let caseFetchCount = 0;
    let gatesFetchCount = 0;
    const pendingGate = {
      gate_id: 'gate-1',
      case_id: 'case-1',
      gate_type: 'onboarding_officer_decision',
      status: 'pending',
      source_node: 'wait_for_officer_decision',
      resume_node: 'apply_officer_decision',
      summary: '온보딩 검토 필요',
      created_at: '2026-06-12T00:00:00+00:00',
    };
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url === '/api/cases/case-1') {
        caseFetchCount += 1;
        return {
          ok: true,
          json: async () => ({
            case_id: 'case-1',
            playbook_id: 'student',
            run_status: caseFetchCount === 1 ? 'waiting_human' : 'paused',
            onboarding_status: caseFetchCount === 1 ? 'OFFICER_DECISION_PENDING' : 'LIMITED_ACCOUNT_ACTIVE',
            next_node: caseFetchCount === 1 ? 'apply_officer_decision' : 'create_settlement_plan',
            state: {},
          }),
        };
      }
      if (url === '/api/cases/case-1/gates') {
        gatesFetchCount += 1;
        return {
          ok: true,
          json: async () => (gatesFetchCount === 1 ? [pendingGate] : []),
        };
      }
      if (url === '/api/cases/case-1/audit-events' || url === '/api/cases/case-1/documents') {
        return {
          ok: true,
          json: async () => [],
        };
      }
      return {
        ok: false,
        json: async () => ({ detail: `unexpected ${url}` }),
      };
    });
    vi.stubGlobal('fetch', fetchMock);

    render(<App />);

    expect(await screen.findByRole('heading', { name: '온보딩 심사 대기' })).toBeInTheDocument();
    expect(FakeEventSource.instances[0].url).toBe('/api/events/customer/case-1');

    act(() => {
      FakeEventSource.instances[0].emit('case_updated', {
        event_id: 'event-2',
        event_type: 'case_updated',
        scope: 'customer',
        case_id: 'case-1',
        reason: 'human_gate_resolved',
        created_at: '2026-06-12T00:00:00+00:00',
      });
    });

    expect(await screen.findByRole('heading', { name: '문서 업로드/파싱' })).toBeInTheDocument();
    expect(screen.getByText('심사 상태가 업데이트되었습니다.')).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledWith('/api/cases/case-1', expect.objectContaining({ method: 'GET' }));
  });

  it('does not render the global runtime inspector on the default app surface', () => {
    render(<App />);

    expect(screen.queryByRole('heading', { name: 'Agent Timeline' })).not.toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Raw Event' })).not.toBeInTheDocument();
  });
});
