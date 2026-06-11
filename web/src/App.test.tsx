import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import App from './App';

describe('App', () => {
  beforeEach(() => {
    window.history.pushState({}, '', '/');
    window.localStorage.clear();
    vi.restoreAllMocks();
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
    expect(screen.getByRole('heading', { name: '송금 사전심사' })).toBeInTheDocument();
    expect(screen.queryByLabelText('Case journey')).not.toBeInTheDocument();
  });

  it('does not render the global runtime inspector on the default app surface', () => {
    render(<App />);

    expect(screen.queryByRole('heading', { name: 'Agent Timeline' })).not.toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Raw Event' })).not.toBeInTheDocument();
  });
});
