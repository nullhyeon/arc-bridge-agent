import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import App from './App';

describe('App', () => {
  it('renders the workspace scaffold', () => {
    render(<App />);

    expect(screen.getByText('전북은행 Agent Runtime')).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Arc Bridge Agent' })).toBeInTheDocument();
  });
});
