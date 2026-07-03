import { describe, expect, it } from 'vitest';
import type { BankingTransactionResponse } from '../api/types';
import { journeyStages, journeyStagesForLanguage, stageFromSnapshot } from './journey';
import { requiredDocumentsForPlaybook } from './playbooks';
import { bankingPresets } from './presets';
import { buildTimeline } from './timeline';

describe('demo domain', () => {
  it('uses customer-facing journey labels', () => {
    expect(journeyStages.map((stage) => stage.label)).toEqual([
      '고객정보',
      '서류 제출',
      '서류 확인 중',
      '제한계좌',
      '입금/송금',
      '송금 확인',
      'ARC 등록',
      '일반계좌 전환',
      '완료',
    ]);
  });

  it('supports English and Chinese journey labels', () => {
    expect(journeyStagesForLanguage('en').map((stage) => stage.label)).toEqual([
      'Customer info',
      'Documents',
      'Under review',
      'Limited account',
      'Banking',
      'Transfer check',
      'ARC upload',
      'Account conversion',
      'Complete',
    ]);
    expect(journeyStagesForLanguage('zh').map((stage) => stage.label)).toEqual([
      '客户信息',
      '资料提交',
      '审核中',
      '限制账户',
      '存取汇款',
      '汇款确认',
      'ARC 登记',
      '普通账户转换',
      '完成',
    ]);
  });

  it('returns required document slots for student and foreign worker', () => {
    expect(requiredDocumentsForPlaybook('student').map((item) => item.documentType)).toEqual([
      'passport',
      'visa',
      'admission_letter',
      'tuition_invoice',
      'residence_proof',
    ]);
    expect(requiredDocumentsForPlaybook('foreign_worker').map((item) => item.documentType)).toEqual([
      'passport',
      'visa',
      'employment_contract',
      'workplace_confirmation',
      'residence_proof',
    ]);
  });

  it('maps backend state to journey stages', () => {
    expect(stageFromSnapshot({ accountStatus: 'none' })).toBe('case_setup');
    expect(stageFromSnapshot({
      caseId: 'case-1',
      gateType: 'onboarding_officer_decision',
      accountStatus: 'none',
      nextNode: 'apply_officer_decision',
    })).toBe('onboarding_review');
    expect(stageFromSnapshot({
      caseId: 'case-1',
      gateType: 'transaction_exception_review',
      accountStatus: 'limited',
      nextNode: 'apply_exception_decision',
    })).toBe('transfer_review');
    expect(stageFromSnapshot({
      caseId: 'case-1',
      accountStatus: 'limited',
      nextNode: 'receive_arc_document',
    })).toBe('arc_upload');
    expect(stageFromSnapshot({
      caseId: 'case-1',
      gateType: 'arc_conversion_decision',
      accountStatus: 'limited',
      nextNode: 'apply_conversion_decision',
    })).toBe('conversion_review');
    expect(stageFromSnapshot({
      caseId: 'case-1',
      accountStatus: 'standard',
      onboardingStatus: 'COMPLETED',
    })).toBe('completed');
  });

  it('keeps the journey stage from onboarding status when transient gate data is missing', () => {
    expect(stageFromSnapshot({
      caseId: 'case-1',
      accountStatus: 'standard',
    })).toBe('completed');
    expect(stageFromSnapshot({
      caseId: 'case-1',
      accountStatus: 'limited',
      onboardingStatus: 'ARC_CONVERSION_READY',
    })).toBe('conversion_review');
    expect(stageFromSnapshot({
      caseId: 'case-1',
      accountStatus: 'none',
      onboardingStatus: 'SETTLEMENT_MODE_ACTIVE',
    })).toBe('banking');
    expect(stageFromSnapshot({
      caseId: 'case-1',
      accountStatus: 'none',
      onboardingStatus: 'LIMITED_ACCOUNT_ACTIVE',
    })).toBe('banking');
    expect(stageFromSnapshot({
      caseId: 'case-1',
      accountStatus: 'none',
      onboardingStatus: 'OFFICER_DECISION_PENDING',
    })).toBe('onboarding_review');
  });

  it('defines stable transaction presets', () => {
    expect(bankingPresets.livingExpenseDeposit.amount).toBe(15_000_000);
    expect(bankingPresets.normalTuitionTransfer.evidence_document_types).toEqual([
      'tuition_invoice',
      'admission_letter',
    ]);
    expect(bankingPresets.riskyHousingTransfer.evidence_document_types).toEqual([]);
  });

  it('builds timeline items from audit and gate signals', () => {
    const timeline = buildTimeline({
      auditEvents: [{
        event_id: 'event-1',
        event_type: 'CASE_CREATED',
        actor_type: 'agent',
        message: 'Created',
        payload_json: {},
        created_at: '2026-06-08T00:00:00Z',
        case_id: 'case-1',
      }],
      gates: [{
        gate_id: 'gate-1',
        case_id: 'case-1',
        gate_type: 'onboarding_officer_decision',
        status: 'pending',
        source_node: 'wait_for_officer_decision',
        resume_node: 'apply_officer_decision',
        summary: 'Review',
        created_at: '2026-06-08T00:00:01Z',
      }],
      transactions: [],
    });

    expect(timeline.map((item) => item.kind)).toContain('audit');
    expect(timeline.map((item) => item.kind)).toContain('gate');
  });

  it('surfaces policy and risk details from transaction agent_result_json', () => {
    const transaction: BankingTransactionResponse = {
      transaction_id: 'tx-risky',
      account_id: 'account-1',
      case_id: 'case-1',
      transaction_type: 'TRANSFER',
      purpose_id: 'housing_deposit',
      amount: 8_000_000,
      currency: 'KRW',
      counterparty_name: 'Park Jisoo',
      expected_counterparty_name: 'Park Jisoo',
      status: 'PENDING_REVIEW',
      agent_review_status: 'REVIEW_REQUIRED',
      balance_before: 10_000_000,
      balance_after: 10_000_000,
      sandbox_result: 'PENDING_REVIEW',
      sandbox_reason_codes: ['LIMIT_EXCEEDED'],
      event_json: {},
      agent_result_json: {
        risk_signals: ['limit_exceeded', 'lessor_account_unverified'],
        policy_assessment: {
          summary: 'Officer review required.',
          policy_ref_ids: ['settlement_transaction_review_policy#TX-007'],
        },
      },
      created_at: '2026-06-08T00:00:00Z',
      updated_at: '2026-06-08T00:00:00Z',
    };

    const timeline = buildTimeline({
      auditEvents: [],
      gates: [],
      transactions: [transaction],
    });

    expect(JSON.stringify(timeline[0].detail)).toContain('settlement_transaction_review_policy#TX-007');
  });
});
