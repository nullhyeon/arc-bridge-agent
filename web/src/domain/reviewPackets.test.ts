import { describe, expect, it } from 'vitest';
import type { GateType } from '../api/types';
import { getDemoReviewPacket } from './reviewPackets';

const gateTypes: GateType[] = [
  'onboarding_officer_decision',
  'transaction_exception_review',
  'arc_conversion_decision',
];

describe('demo review packets', () => {
  it('returns evidence stack content for every officer gate', () => {
    for (const gateType of gateTypes) {
      const packet = getDemoReviewPacket(gateType);

      expect(packet.title).toBeTruthy();
      expect(packet.badge).toBeTruthy();
      expect(packet.summary).toBeTruthy();
      expect(packet.chainSteps.map((step) => step.label)).toEqual([
        '문서·거래 확인',
        'Rule Engine',
        'Policy RAG',
        'LLM Evidence',
        'Human Gate',
      ]);
      expect(packet.decisionReasons.length).toBeGreaterThan(0);
      expect(packet.facts.length).toBeGreaterThan(0);
      expect(packet.findings.length).toBeGreaterThan(0);
      expect(packet.policyRefs.length).toBeGreaterThan(0);
      expect(packet.policyRefs.every((policyRef) => policyRef.checkpoints.length > 0)).toBe(true);
      expect(packet.agentExplanation).toBeTruthy();
      expect(packet.agentExplanation).not.toMatch(/Rule Engine|Policy RAG|LLM Evidence|Human Gate|Agent는/);
    }
  });

  it('exposes compact risk labels for the risky transfer review packet', () => {
    const packet = getDemoReviewPacket('transaction_exception_review');

    expect(packet.riskSignals).toContain('LIMIT_EXCEEDED');
    expect(packet.riskSignals).toContain('LESSOR_ACCOUNT_UNVERIFIED');
    expect(packet.riskSignals).toContain('MISSING_REQUIRED_EVIDENCE');
    expect(packet.riskSignals).not.toContain('PAYEE_MISMATCH');
  });

  it('keeps policy evidence separate from final officer decisions', () => {
    for (const gateType of gateTypes) {
      const packet = getDemoReviewPacket(gateType);
      const combinedText = [
        packet.summary,
        packet.agentExplanation,
        ...packet.policyRefs.map((policyRef) => policyRef.excerpt),
      ].join(' ');

      expect(combinedText).not.toContain('RAG approved');
      expect(combinedText).not.toContain('RAG rejected');
      expect(combinedText).not.toContain('Policy approved');
      expect(combinedText).not.toContain('Policy rejected');
    }
  });
});
