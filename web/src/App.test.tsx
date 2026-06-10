import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import App from './App';

describe('App', () => {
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

  it('does not render the global runtime inspector on the default app surface', () => {
    render(<App />);

    expect(screen.queryByRole('heading', { name: 'Agent Timeline' })).not.toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Raw Event' })).not.toBeInTheDocument();
  });
});
