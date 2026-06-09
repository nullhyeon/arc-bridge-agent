import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import App from './App';

describe('App', () => {
  it('renders the workspace scaffold', () => {
    render(<App />);

    expect(screen.getByText('전북은행 Agent Runtime')).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: '고객정보' })).toBeInTheDocument();
    expect(screen.getByLabelText('Case journey')).toBeInTheDocument();
  });

  it('does not render the global runtime inspector on the default app surface', () => {
    render(<App />);

    expect(screen.queryByRole('heading', { name: 'Agent Timeline' })).not.toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Raw Event' })).not.toBeInTheDocument();
  });
});
