import { act, renderHook } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { useDemoWorkspace } from './useDemoWorkspace';

describe('useDemoWorkspace', () => {
  it('creates a case and reaches onboarding review after document upload and run', async () => {
    const uploadedPassport = {
      case_id: 'case-1',
      document_id: 'doc-passport',
      document_type: 'passport',
      source_type: 'uploaded_file',
    };
    const api = {
      createCase: vi.fn().mockResolvedValue({
        case_id: 'case-1',
        playbook_id: 'student',
        run_status: 'created',
        onboarding_status: 'CASE_CREATED',
      }),
      uploadDocumentBatch: vi.fn().mockResolvedValue({ case_id: 'case-1', documents: [uploadedPassport] }),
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
      listDocuments: vi.fn().mockResolvedValueOnce([]).mockResolvedValue([uploadedPassport]),
      createLimitedAccount: vi.fn(),
      submitGateDecision: vi.fn(),
      getAccount: vi.fn(),
      createDeposit: vi.fn(),
      createTransfer: vi.fn(),
      listTransactions: vi.fn().mockResolvedValue([]),
    };

    const { result } = renderHook(() => useDemoWorkspace(api as never, { parseMs: 0, agentMs: 0 }));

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
    expect(result.current.documents).toEqual([uploadedPassport]);
  });

  it('runs banking presets and surfaces a risky transfer review gate', async () => {
    const api = {
      createCase: vi.fn(),
      uploadDocumentBatch: vi.fn(),
      runCase: vi.fn(),
      getCase: vi.fn(),
      listGates: vi.fn(),
      listAuditEvents: vi.fn(),
      listDocuments: vi.fn().mockResolvedValue([]),
      createLimitedAccount: vi.fn(),
      submitGateDecision: vi.fn(),
      getAccount: vi.fn().mockResolvedValue({
        account_id: 'account-1',
        case_id: 'case-1',
        account_type: 'LIMITED',
        status: 'ACTIVE_LIMITED',
        balance: 10_000_000,
        currency: 'KRW',
        daily_transfer_limit: 5_000_000,
        created_at: '2026-06-08T00:00:00Z',
        updated_at: '2026-06-08T00:00:00Z',
      }),
      createDeposit: vi.fn().mockResolvedValue({
        transaction_id: 'tx-deposit',
        status: 'SUCCESS',
        agent_review_status: 'NORMAL',
        agent_result_json: {},
        created_at: '2026-06-08T00:00:00Z',
      }),
      createTransfer: vi.fn()
        .mockResolvedValueOnce({
          transaction_id: 'tx-normal',
          status: 'SUCCESS',
          agent_review_status: 'NORMAL',
          agent_result_json: {},
          created_at: '2026-06-08T00:00:00Z',
        })
        .mockResolvedValueOnce({
          transaction_id: 'tx-risky',
          status: 'PENDING_REVIEW',
          agent_review_status: 'REVIEW_REQUIRED',
          agent_result_json: {
            gate: {
              gate_id: 'gate-risky',
              case_id: 'case-1',
              gate_type: 'transaction_exception_review',
              status: 'PENDING',
              source_node: 'wait_for_exception_decision',
              resume_node: 'apply_exception_decision',
              summary: 'Risky transfer',
              created_at: '2026-06-08T00:00:01Z',
            },
          },
          created_at: '2026-06-08T00:00:01Z',
        }),
      listTransactions: vi.fn().mockResolvedValue([]),
    };

    const { result } = renderHook(() => useDemoWorkspace(api as never));

    act(() => {
      result.current.setAccount({
        account_id: 'account-1',
        case_id: 'case-1',
        account_type: 'LIMITED',
        status: 'ACTIVE_LIMITED',
        balance: 0,
        currency: 'KRW',
        daily_transfer_limit: 5_000_000,
        created_at: '2026-06-08T00:00:00Z',
        updated_at: '2026-06-08T00:00:00Z',
      });
    });

    await act(async () => {
      await result.current.runLivingExpenseDeposit();
      await result.current.runNormalTuitionTransfer();
      await result.current.runRiskyHousingTransfer();
    });

    expect(api.createDeposit).toHaveBeenCalledWith('account-1', expect.objectContaining({ purpose_id: 'living_expense' }));
    expect(api.createTransfer).toHaveBeenNthCalledWith(1, 'account-1', expect.objectContaining({ purpose_id: 'tuition' }));
    expect(api.createTransfer).toHaveBeenNthCalledWith(2, 'account-1', expect.objectContaining({ purpose_id: 'housing_deposit' }));
    expect(result.current.currentGate?.gate_type).toBe('transaction_exception_review');
    expect(result.current.activeStage).toBe('transfer_review');
  });

  it('maps transfer form values to the risky housing deposit request', async () => {
    const riskyGate = {
      gate_id: 'gate-risky',
      case_id: 'case-1',
      gate_type: 'transaction_exception_review',
      status: 'PENDING',
      source_node: 'wait_for_exception_decision',
      resume_node: 'apply_exception_decision',
      summary: 'Risky transfer',
      created_at: '2026-06-08T00:00:01Z',
    };
    const api = {
      createCase: vi.fn(),
      uploadDocumentBatch: vi.fn(),
      runCase: vi.fn(),
      getCase: vi.fn(),
      listGates: vi.fn(),
      listAuditEvents: vi.fn(),
      listDocuments: vi.fn().mockResolvedValue([]),
      createLimitedAccount: vi.fn(),
      submitGateDecision: vi.fn(),
      getAccount: vi.fn().mockResolvedValue({
        account_id: 'account-1',
        case_id: 'case-1',
        account_type: 'LIMITED',
        status: 'ACTIVE_LIMITED',
        balance: 15_000_000,
        currency: 'KRW',
        daily_transfer_limit: 3_000_000,
        created_at: '2026-06-08T00:00:00Z',
        updated_at: '2026-06-08T00:00:00Z',
      }),
      createDeposit: vi.fn(),
      createTransfer: vi.fn().mockResolvedValue({
        transaction_id: 'tx-risky',
        status: 'PENDING_REVIEW',
        agent_review_status: 'REVIEW_REQUIRED',
        agent_result_json: { gate: riskyGate },
        created_at: '2026-06-08T00:00:01Z',
      }),
      listTransactions: vi.fn().mockResolvedValue([]),
    };

    const { result } = renderHook(() => useDemoWorkspace(api as never, { parseMs: 0, agentMs: 0 }));

    act(() => {
      result.current.setAccount({
        account_id: 'account-1',
        case_id: 'case-1',
        account_type: 'LIMITED',
        status: 'ACTIVE_LIMITED',
        balance: 15_000_000,
        currency: 'KRW',
        daily_transfer_limit: 3_000_000,
        created_at: '2026-06-08T00:00:00Z',
        updated_at: '2026-06-08T00:00:00Z',
      });
    });

    let transfer;
    await act(async () => {
      transfer = await result.current.runTransferFromForm({
        bankName: '전북은행',
        accountNumber: '110123456789',
        payeeName: 'Park Jisoo',
        amount: 8_000_000,
        purposeId: 'housing_deposit',
        senderMemo: '보증금',
        receiverMemo: 'WEI ZHANG',
      });
    });

    expect(api.createTransfer).toHaveBeenCalledWith('account-1', expect.objectContaining({
      amount: 8_000_000,
      currency: 'KRW',
      purpose_id: 'housing_deposit',
      payee_name: 'Park Jisoo',
      expected_payee_name: 'Park Jisoo',
      evidence_document_types: [],
    }));
    expect(transfer).toEqual(expect.objectContaining({ status: 'PENDING_REVIEW' }));
    expect(result.current.currentGate).toBeUndefined();

    act(() => {
      result.current.openTransferReview(riskyGate as never);
    });

    expect(result.current.currentGate?.gate_type).toBe('transaction_exception_review');
  });

  it('maps transfer form values to the normal tuition request', async () => {
    const api = {
      createCase: vi.fn(),
      uploadDocumentBatch: vi.fn(),
      runCase: vi.fn(),
      getCase: vi.fn(),
      listGates: vi.fn(),
      listAuditEvents: vi.fn(),
      listDocuments: vi.fn().mockResolvedValue([]),
      createLimitedAccount: vi.fn(),
      submitGateDecision: vi.fn(),
      getAccount: vi.fn().mockResolvedValue({
        account_id: 'account-1',
        case_id: 'case-1',
        account_type: 'LIMITED',
        status: 'ACTIVE_LIMITED',
        balance: 15_000_000,
        currency: 'KRW',
        daily_transfer_limit: 3_000_000,
        created_at: '2026-06-08T00:00:00Z',
        updated_at: '2026-06-08T00:00:00Z',
      }),
      createDeposit: vi.fn(),
      createTransfer: vi.fn().mockResolvedValue({
        transaction_id: 'tx-normal',
        status: 'SUCCESS',
        agent_review_status: 'NORMAL',
        agent_result_json: {},
        created_at: '2026-06-08T00:00:01Z',
      }),
      listTransactions: vi.fn().mockResolvedValue([]),
    };

    const { result } = renderHook(() => useDemoWorkspace(api as never, { parseMs: 0, agentMs: 0 }));

    act(() => {
      result.current.setAccount({
        account_id: 'account-1',
        case_id: 'case-1',
        account_type: 'LIMITED',
        status: 'ACTIVE_LIMITED',
        balance: 15_000_000,
        currency: 'KRW',
        daily_transfer_limit: 3_000_000,
        created_at: '2026-06-08T00:00:00Z',
        updated_at: '2026-06-08T00:00:00Z',
      });
    });

    await act(async () => {
      await result.current.runTransferFromForm({
        bankName: '전북은행',
        accountNumber: '110000350000',
        payeeName: 'Jeonbuk Global University',
        amount: 3_500_000,
        purposeId: 'tuition',
        senderMemo: '등록금',
        receiverMemo: 'WEI ZHANG',
      });
    });

    expect(api.createTransfer).toHaveBeenCalledWith('account-1', expect.objectContaining({
      amount: 3_500_000,
      currency: 'KRW',
      purpose_id: 'tuition',
      payee_name: 'Jeonbuk Global University',
      expected_payee_name: 'Jeonbuk Global University',
      evidence_document_types: ['tuition_invoice', 'admission_letter'],
    }));
    expect(result.current.currentGate).toBeUndefined();
  });

  it('uploads ARC and surfaces the conversion review gate', async () => {
    const conversionGate = {
      gate_id: 'gate-arc',
      case_id: 'case-1',
      gate_type: 'arc_conversion_decision',
      status: 'PENDING',
      source_node: 'wait_for_conversion_decision',
      resume_node: 'apply_conversion_decision',
      summary: 'ARC matched onboarding profile.',
      created_at: '2026-06-08T00:00:02Z',
    };
    const api = {
      createCase: vi.fn().mockResolvedValue({
        case_id: 'case-1',
        playbook_id: 'student',
        run_status: 'paused',
        onboarding_status: 'OFFICER_APPROVED',
      }),
      uploadDocumentBatch: vi.fn().mockResolvedValue({ case_id: 'case-1', documents: [] }),
      runCase: vi.fn().mockResolvedValue({
        case_id: 'case-1',
        playbook_id: 'student',
        run_status: 'waiting_human',
        onboarding_status: 'CONVERSION_REVIEW_PENDING',
        gate: conversionGate,
      }),
      getCase: vi.fn().mockResolvedValue({
        case_id: 'case-1',
        playbook_id: 'student',
        run_status: 'paused',
        onboarding_status: 'OFFICER_APPROVED',
        next_node: 'receive_arc_document',
        state: {},
      }),
      listGates: vi.fn().mockResolvedValue([]),
      listAuditEvents: vi.fn().mockResolvedValue([]),
      listDocuments: vi.fn().mockResolvedValue([]),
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
      await result.current.uploadArcDocument({
        documentType: 'arc',
        file: new File(['arc'], 'arc.pdf', { type: 'application/pdf' }),
      });
    });

    expect(api.uploadDocumentBatch).toHaveBeenCalledWith('case-1', [
      expect.objectContaining({ documentType: 'arc' }),
    ]);
    expect(api.runCase).toHaveBeenCalledWith('case-1');
    expect(result.current.currentGate?.gate_type).toBe('arc_conversion_decision');
    expect(result.current.activeStage).toBe('conversion_review');
  });
});

describe('useDemoWorkspace stale refresh handling', () => {
  it('drops a case-driven account refresh that resolves after a newer banking refresh', async () => {
    const baseAccount = {
      account_id: 'account-1',
      case_id: 'case-1',
      account_type: 'LIMITED',
      status: 'ACTIVE_LIMITED',
      currency: 'KRW',
      daily_transfer_limit: 3_000_000,
      created_at: '2026-06-08T00:00:00Z',
      updated_at: '2026-06-08T00:00:00Z',
    };
    const staleAccount = { ...baseAccount, balance: 999 };
    const freshAccount = { ...baseAccount, balance: 111 };
    let resolveStale!: (value: typeof staleAccount) => void;
    const stalePromise = new Promise<typeof staleAccount>((resolve) => {
      resolveStale = resolve;
    });
    const api = {
      createCase: vi.fn(),
      uploadDocumentBatch: vi.fn(),
      runCase: vi.fn(),
      getCase: vi.fn().mockResolvedValue({
        case_id: 'case-1',
        playbook_id: 'student',
        run_status: 'running',
        onboarding_status: 'LIMITED_ACCOUNT_ACTIVE',
        state: { limited_account: { account_id: 'account-1' } },
      }),
      listGates: vi.fn().mockResolvedValue([]),
      listAuditEvents: vi.fn().mockResolvedValue([]),
      listDocuments: vi.fn().mockResolvedValue([]),
      createLimitedAccount: vi.fn(),
      submitGateDecision: vi.fn(),
      getAccount: vi.fn()
        .mockReturnValueOnce(stalePromise)
        .mockResolvedValue(freshAccount),
      createDeposit: vi.fn(),
      createTransfer: vi.fn(),
      listTransactions: vi.fn().mockResolvedValue([]),
    };

    const { result } = renderHook(() => useDemoWorkspace(api as never));

    await act(async () => {
      const casePromise = result.current.refreshCase('case-1');
      // Let refreshCase reach its account fetch, which stays pending.
      await new Promise((resolve) => setTimeout(resolve, 0));
      expect(api.getAccount).toHaveBeenCalledTimes(1);
      // A newer direct banking refresh completes first...
      await result.current.refreshBanking('account-1');
      // ...then the stale case-driven fetch resolves and must be dropped.
      resolveStale(staleAccount);
      await casePromise;
    });

    expect(result.current.account?.balance).toBe(111);
  });
});

describe('useDemoWorkspace error handling', () => {
  it('surfaces a failed action through errorMessage instead of rejecting', async () => {
    const api = {
      createCase: vi.fn().mockRejectedValue(new Error('network down')),
      uploadDocumentBatch: vi.fn(),
      runCase: vi.fn(),
      getCase: vi.fn(),
      listGates: vi.fn(),
      listAuditEvents: vi.fn(),
      listDocuments: vi.fn(),
      createLimitedAccount: vi.fn(),
      submitGateDecision: vi.fn(),
      getAccount: vi.fn(),
      createDeposit: vi.fn(),
      createTransfer: vi.fn(),
      listTransactions: vi.fn(),
      documentDownloadUrl: vi.fn(),
    };

    const { result } = renderHook(() => useDemoWorkspace(api as never, { parseMs: 0, agentMs: 0 }));

    let summary: unknown = 'sentinel';
    await act(async () => {
      summary = await result.current.createCase();
    });

    expect(summary).toBeUndefined();
    expect(result.current.errorMessage).toBe('network down');
    expect(result.current.isBusy).toBe(false);

    act(() => {
      result.current.clearError();
    });
    expect(result.current.errorMessage).toBeUndefined();
  });
});
