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
      expect(packet.findings.length).toBeGreaterThan(0);
      expect(packet.policyRefs.length).toBeGreaterThan(0);
      expect(packet.agentExplanation).toBeTruthy();
    }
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
