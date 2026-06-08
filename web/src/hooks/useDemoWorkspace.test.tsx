import { act, renderHook } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { useDemoWorkspace } from './useDemoWorkspace';

describe('useDemoWorkspace', () => {
  it('creates a case and reaches onboarding review after document upload and run', async () => {
    const api = {
      createCase: vi.fn().mockResolvedValue({
        case_id: 'case-1',
        playbook_id: 'student',
        run_status: 'created',
        onboarding_status: 'CASE_CREATED',
      }),
      uploadDocumentBatch: vi.fn().mockResolvedValue({ case_id: 'case-1', documents: [] }),
      runCase: vi.fn().mockResolvedValue({
        case_id: 'case-1',
        playbook_id: 'student',
        run_status: 'waiting_human',
        onboarding_status: 'OFFICER_DECISION_PENDING',
        gate: {
          gate_id: 'gate-1',
          case_id: 'case-1',
          gate_type: 'onboarding_officer_decision',
          status: 'pending',
          source_node: 'wait_for_officer_decision',
          resume_node: 'apply_officer_decision',
          summary: 'Review',
          created_at: '2026-06-08T00:00:00Z',
        },
      }),
      getCase: vi.fn().mockResolvedValue({
        case_id: 'case-1',
        playbook_id: 'student',
        run_status: 'waiting_human',
        onboarding_status: 'OFFICER_DECISION_PENDING',
        state: {},
      }),
      listGates: vi.fn().mockResolvedValue([]),
      listAuditEvents: vi.fn().mockResolvedValue([]),
      createLimitedAccount: vi.fn(),
      submitGateDecision: vi.fn(),
      getAccount: vi.fn(),
      createDeposit: vi.fn(),
      createTransfer: vi.fn(),
      listTransactions: vi.fn().mockResolvedValue([]),
    };

    const { result } = renderHook(() => useDemoWorkspace(api as never));

    await act(async () => {
      await result.current.createCase();
    });

    await act(async () => {
      await result.current.uploadInitialDocuments([
        { documentType: 'passport', file: new File(['x'], 'passport.pdf', { type: 'application/pdf' }) },
      ]);
    });

    expect(result.current.currentGate?.gate_type).toBe('onboarding_officer_decision');
    expect(result.current.activeStage).toBe('onboarding_review');
  });
});
