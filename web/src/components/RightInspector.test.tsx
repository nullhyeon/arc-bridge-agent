import { render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { RightInspector } from './RightInspector';

describe('RightInspector', () => {
  it('renders structured risk and policy evidence', () => {
    render(
      <RightInspector
        selectedId="tx-risky"
        onSelect={vi.fn()}
        timeline={[
          {
            id: 'tx-risky',
            kind: 'transaction',
            title: 'TRANSFER PENDING_REVIEW',
            status: 'review',
            timestamp: '2026-06-08T00:00:00Z',
            detail: {
              risk_signals: ['limit_exceeded', 'lessor_account_unverified'],
              policy_assessment: {
                summary: 'Officer review required.',
                policy_ref_ids: ['settlement_transaction_review_policy#TX-007'],
              },
            },
          },
        ]}
      />,
    );

    expect(screen.getByRole('heading', { name: 'Risk Signals' })).toBeInTheDocument();
    expect(screen.getByText('lessor_account_unverified')).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Policy Evidence' })).toBeInTheDocument();
    expect(screen.getByText('settlement_transaction_review_policy#TX-007')).toBeInTheDocument();
  });
});
