import type { GateType } from '../api/types';
import { arcConversionReviewPacket } from './reviewPacketsArc';
import { onboardingReviewPacket } from './reviewPacketsOnboarding';
import { transactionExceptionReviewPacket } from './reviewPacketsTransaction';

export type ReviewPacketStatus = 'pass' | 'review' | 'risk';
export type ReviewPacketChainStatus = 'pass' | 'risk' | 'matched' | 'summary' | 'pending' | 'review';

export interface ReviewPacketChainStep {
  readonly label: string;
  readonly status: ReviewPacketChainStatus;
  readonly description: string;
}

export interface ReviewPacketFinding {
  readonly label: string;
  readonly status: ReviewPacketStatus;
  readonly detail: string;
}

export interface ReviewPacketPolicyRef {
  readonly refId: string;
  readonly title: string;
  readonly excerpt: string;
  readonly checkpoints: readonly string[];
}

export interface ReviewPacketFact {
  readonly label: string;
  readonly value: string;
  readonly detail: string;
  readonly status: ReviewPacketStatus;
}

export interface DemoReviewPacket {
  readonly title: string;
  readonly badge: string;
  readonly summary: string;
  readonly chainSteps: readonly ReviewPacketChainStep[];
  readonly decisionReasons: readonly string[];
  readonly riskSignals: readonly string[];
  readonly facts: readonly ReviewPacketFact[];
  readonly findings: readonly ReviewPacketFinding[];
  readonly policyRefs: readonly ReviewPacketPolicyRef[];
  readonly agentExplanation: string;
}

const REVIEW_PACKETS = {
  onboarding_officer_decision: onboardingReviewPacket,
  transaction_exception_review: transactionExceptionReviewPacket,
  arc_conversion_decision: arcConversionReviewPacket,
} satisfies Record<GateType, DemoReviewPacket>;

export function getDemoReviewPacket(gateType: GateType): DemoReviewPacket {
  return REVIEW_PACKETS[gateType];
}
