import { act, render, screen, waitFor } from '@testing-library/react';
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

  it('starts from a customer language entry screen instead of the runtime journey', () => {
    render(<App />);

    expect(screen.getByRole('heading', { name: '서비스 언어를 선택해 주세요' })).toBeInTheDocument();
    expect(screen.getByRole('radio', { name: '한국어' })).toBeChecked();
    expect(screen.getByRole('radio', { name: 'English' })).toBeInTheDocument();
    expect(screen.getByRole('radio', { name: '中文' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /외국인 금융정착/ })).not.toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: '신청 정보 확인' })).not.toBeInTheDocument();
    expect(screen.queryByLabelText('서비스 진행 현황')).not.toBeInTheDocument();
    expect(screen.queryByText('전북은행 Agent Runtime')).not.toBeInTheDocument();
  });

  it('enters the runtime journey from the foreign settlement service card', async () => {
    const user = userEvent.setup();
    render(<App />);

    await user.click(screen.getByRole('button', { name: '시작하기' }));
    await user.click(screen.getByRole('button', { name: /외국인 금융정착/ }));

    expect(screen.getByText('개인 > My뱅킹 > 외국인 금융정착')).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: '외국인 금융정착' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: '신청 정보 입력' })).toBeInTheDocument();
    expect(screen.getByLabelText('서비스 진행 현황')).toBeInTheDocument();
    expect(screen.queryByText('Agent Runtime 내장 서비스')).not.toBeInTheDocument();
    expect(screen.queryByText('Playbook')).not.toBeInTheDocument();
    expect(screen.queryByText(/Case /)).not.toBeInTheDocument();
    expect(screen.queryByText('Customer View')).not.toBeInTheDocument();
  });

  it('starts a fresh customer application even when an old active case is stored', async () => {
    window.localStorage.setItem('arc-bridge-customer-language', 'ko');
    window.localStorage.setItem('arcBridge.activeCaseId', 'case-old-arc');
    const user = userEvent.setup();

    render(<App />);

    await user.click(screen.getByRole('button', { name: /외국인 금융정착/ }));

    await waitFor(() => expect(window.location.pathname).toBe('/customer'));
    expect(window.localStorage.getItem('arcBridge.activeCaseId')).toBeNull();
    expect(screen.getByRole('heading', { name: '신청 정보 입력' })).toBeInTheDocument();
  });

  it('continues from customer application input to application confirmation', async () => {
    const user = userEvent.setup();
    render(<App />);

    await user.click(screen.getByRole('button', { name: '시작하기' }));
    await user.click(screen.getByRole('button', { name: /외국인 금융정착/ }));
    await user.clear(screen.getByLabelText('영문 이름'));
    await user.type(screen.getByLabelText('영문 이름'), 'Li Mei');
    await user.click(screen.getByLabelText('주거 보증금 송금 준비'));
    await user.click(screen.getByRole('button', { name: '입력 내용 확인' }));

    expect(screen.getByRole('heading', { name: '신청 정보 확인' })).toBeInTheDocument();
    expect(screen.getByText('Li Mei')).toBeInTheDocument();
    expect(screen.getByText('등록금 납부 준비')).toBeInTheDocument();
    expect(screen.queryByText('주거 보증금 송금 준비')).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: '수정하기' })).toBeInTheDocument();
  });

  it('shows the English service hub after English language start', async () => {
    const user = userEvent.setup();
    render(<App />);

    await user.click(screen.getByRole('radio', { name: 'English' }));
    await user.click(screen.getByRole('button', { name: 'Start' }));

    expect(screen.getByRole('heading', { name: 'Easy banking for everyone, with JB Bank' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Foreign Resident Banking/ })).toBeInTheDocument();
  });

  it('shows the Chinese service hub after Chinese language start', async () => {
    const user = userEvent.setup();
    render(<App />);

    await user.click(screen.getByRole('radio', { name: '中文' }));
    await user.click(screen.getByRole('button', { name: '开始' }));

    expect(screen.getByRole('heading', { name: '人人都能轻松使用的金融服务，尽在 JB银行' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /外国人金融安居/ })).toBeInTheDocument();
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
    expect(await screen.findByText('송금 사전심사')).toBeInTheDocument();
    expect(screen.getByText('업무 유형')).toBeInTheDocument();
    expect(screen.getByText('SLA')).toBeInTheDocument();
    expect(screen.getByText('필요 조치')).toBeInTheDocument();
    expect(screen.queryByLabelText('서비스 진행 현황')).not.toBeInTheDocument();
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

    expect(await screen.findByText('송금 사전심사')).toBeInTheDocument();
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

    expect(await screen.findByRole('heading', { name: '거주증빙 원본 확인 중' })).toBeInTheDocument();
    expect(screen.getByText('지금은 추가 입력 없이 담당자 확인을 기다리는 단계입니다.')).toBeInTheDocument();
    expect(screen.queryByText('상태 새로고침')).not.toBeInTheDocument();
    expect(screen.queryByText('업무 ID')).not.toBeInTheDocument();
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

    expect(await screen.findByRole('heading', { name: '서류 제출' })).toBeInTheDocument();
    expect(screen.getByText('심사 상태가 업데이트되었습니다.')).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledWith('/api/cases/case-1', expect.objectContaining({ method: 'GET' }));
  });

  it('does not render the global runtime inspector on the default app surface', () => {
    render(<App />);

    expect(screen.queryByRole('heading', { name: 'Agent Timeline' })).not.toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Raw Event' })).not.toBeInTheDocument();
  });
});
