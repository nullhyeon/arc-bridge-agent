import type { GateResponse, GateType, OfficerTaskItem } from '../api/types';
import { extractRealOfficerPacket, formatReceivedAtLabel } from '../domain/officerPacketView';
import type {
  DemoReviewPacket,
  ReviewPacketFact,
  ReviewPacketFinding,
  ReviewPacketPolicyRef,
  ReviewPacketStatus,
} from '../domain/reviewPackets';
import { getDemoReviewPacket } from '../domain/reviewPackets';

export type OfficerReviewTone = 'review' | 'risk';
export type OfficerItemStatus = ReviewPacketStatus | 'baseline';
export type OfficerItemIcon = 'amount' | 'bank' | 'calendar' | 'document' | 'person' | 'shield' | 'school';

export interface OfficerReviewCopy {
  readonly title: string;
  readonly badge: string;
  readonly stateLabel: string;
  readonly highlightTitle: string;
  readonly highlightDescription: string;
  readonly customerName: string;
  readonly workId: string;
  readonly receivedAtLabel: string;
  readonly tone: OfficerReviewTone;
  readonly keyItems: readonly OfficerKeyItem[];
}

export type ReviewEvidenceRow =
  | {
      readonly kind: 'fact';
      readonly label: string;
      readonly value: string;
      readonly detail: string;
      readonly status: ReviewPacketStatus;
    }
  | {
      readonly kind: 'finding';
      readonly label: string;
      readonly detail: string;
      readonly status: ReviewPacketStatus;
    };

export interface OfficerKeyItem {
  readonly icon: OfficerItemIcon;
  readonly label: string;
  readonly value: string;
  readonly detail: string;
  readonly status: OfficerItemStatus;
}

const OFFICER_REVIEW_COPY = {
  onboarding_officer_decision: {
    title: '온보딩 심사 패킷',
    badge: '담당자 확인 필요',
    stateLabel: '담당자 확인 필요',
    highlightTitle: '거주증빙 원본 확인 필요',
    highlightDescription: '고객 정보와 체류 목적은 대체로 일치하지만 제한계좌 발급 전 거주증빙 원본 유효성을 확인해야 합니다.',
    customerName: 'WEI ZHANG',
    workId: 'ONB-019',
    receivedAtLabel: '2026.06.10 09:18',
    tone: 'review',
    keyItems: [
      {
        icon: 'person',
        label: '고객명',
        value: 'WEI ZHANG',
        detail: '여권과 입학허가서 신청자명이 동일합니다.',
        status: 'pass',
      },
      {
        icon: 'shield',
        label: '체류 목적',
        value: 'D-2 / Student',
        detail: '유학생 온보딩 목적과 부합합니다.',
        status: 'pass',
      },
      {
        icon: 'school',
        label: '교육기관',
        value: 'Jeonju Global University',
        detail: '입학허가서와 등록금 고지서 학교명이 일치합니다.',
        status: 'pass',
      },
      {
        icon: 'document',
        label: '거주증빙',
        value: '원본 확인 필요',
        detail: '기숙사 또는 주소 증빙의 유효성 확인이 필요합니다.',
        status: 'review',
      },
    ],
  },
  transaction_exception_review: {
    title: '송금 사전심사 패킷',
    badge: '송금 실행 전 보류',
    stateLabel: '송금 실행 전 보류',
    highlightTitle: '8,000,000 KRW / 한도 3,000,000 KRW / 실행 전 보류',
    highlightDescription: '보증금 송금 요청은 한도를 초과해 거래 실행 전 상태로 멈춰 있으며 담당자 확인 후 처리됩니다.',
    customerName: 'WEI ZHANG',
    workId: 'TX-007',
    receivedAtLabel: '2026.06.10 14:22',
    tone: 'risk',
    keyItems: [
      {
        icon: 'amount',
        label: '요청 금액',
        value: '8,000,000 KRW',
        detail: '일일 한도 3,000,000 KRW 초과',
        status: 'risk',
      },
      {
        icon: 'calendar',
        label: '일일 한도',
        value: '3,000,000 KRW',
        detail: '제한계좌 기준값',
        status: 'baseline',
      },
      {
        icon: 'person',
        label: '수취인',
        value: 'Park Jisoo',
        detail: '계약상 임대인 후보와 일치합니다.',
        status: 'baseline',
      },
      {
        icon: 'document',
        label: '임대차계약서',
        value: '보증금 송금 목적 확인 필요',
        detail: '계약 당사자와 금액 원본 확인 필요',
        status: 'review',
      },
      {
        icon: 'bank',
        label: '임대인 계좌 증빙',
        value: '계좌 소유 확인 문서 필요',
        detail: '수취인 계좌 소유 확인 필요',
        status: 'review',
      },
    ],
  },
  arc_conversion_decision: {
    title: '일반계좌 전환 패킷',
    badge: '전환 승인 검토',
    stateLabel: '전환 승인 검토',
    highlightTitle: 'ARC 원본 및 기존 고객정보 동일성 확인',
    highlightDescription: 'ARC 영문명, 생년월일, 기존 제한계좌 상태를 비교한 뒤 일반계좌 전환 여부를 결정합니다.',
    customerName: 'WEI ZHANG',
    workId: 'ARC-014',
    receivedAtLabel: '2026.06.10 16:40',
    tone: 'review',
    keyItems: [
      {
        icon: 'person',
        label: 'ARC 영문명',
        value: 'WEI ZHANG',
        detail: '기존 여권 및 온보딩 기록과 비교 필요',
        status: 'review',
      },
      {
        icon: 'calendar',
        label: '생년월일',
        value: '2001-03-14',
        detail: '기존 고객정보와 동일성 확인 필요',
        status: 'review',
      },
      {
        icon: 'bank',
        label: '기존 제한계좌',
        value: 'ACTIVE_LIMITED',
        detail: '동일 케이스 아래 이용 이력이 유지됩니다.',
        status: 'pass',
      },
      {
        icon: 'document',
        label: 'ARC 원본',
        value: '원본 확인 필요',
        detail: '일반계좌 전환 전 담당자 확인 대상',
        status: 'review',
      },
    ],
  },
} satisfies Record<GateType, OfficerReviewCopy>;

export function getOfficerReviewCopy(gateType: GateType): OfficerReviewCopy {
  return OFFICER_REVIEW_COPY[gateType];
}

export interface ResolvedOfficerReview {
  readonly title: string;
  readonly badge: string;
  readonly tone: OfficerReviewTone;
  readonly customerName: string;
  readonly workId: string;
  readonly receivedAtLabel: string;
  readonly highlightTitle: string;
  readonly highlightDescription: string;
  readonly summary: string;
  readonly decisionReasons: readonly string[];
  readonly riskSignals: readonly string[];
  readonly keyItems: readonly OfficerKeyItem[];
  readonly evidenceRows: readonly ReviewEvidenceRow[];
  readonly policyRefs: readonly ReviewPacketPolicyRef[];
  readonly agentExplanation: string;
}

export function resolveOfficerReview({
  gate,
  task,
  caseState,
}: {
  gate: GateResponse;
  task?: OfficerTaskItem | null;
  caseState?: Record<string, unknown> | null;
}): ResolvedOfficerReview {
  const copy = getOfficerReviewCopy(gate.gate_type);
  const preset = getDemoReviewPacket(gate.gate_type);
  const real = extractRealOfficerPacket({ gate, task, caseState });

  // Once a live packet exists, never blend in preset evidence: a fabricated
  // finding or policy quote next to real data would mislead the reviewer.
  const facts = real.hasLivePacket ? real.facts : preset.facts;
  const findings = real.hasLivePacket ? real.findings : preset.findings;
  const summary = real.summary ?? preset.summary;

  return {
    title: copy.title,
    badge: copy.badge,
    tone: copy.tone,
    customerName: real.customerName ?? copy.customerName,
    workId: real.workId ?? copy.workId,
    receivedAtLabel:
      real.receivedAt === undefined ? copy.receivedAtLabel : formatReceivedAtLabel(real.receivedAt),
    highlightTitle: real.decisionReasons?.[0] ?? copy.highlightTitle,
    highlightDescription: real.summary ?? copy.highlightDescription,
    summary,
    decisionReasons: real.decisionReasons ?? preset.decisionReasons,
    riskSignals: real.riskSignals ?? preset.riskSignals,
    keyItems: real.hasLivePacket ? keyItemsFromEvidence(facts, findings) : copy.keyItems,
    evidenceRows: [
      ...facts.map((fact) => factEvidenceRow(fact)),
      ...findings.map((finding) => findingEvidenceRow(finding)),
    ],
    policyRefs: real.hasLivePacket ? real.policyRefs : preset.policyRefs,
    agentExplanation: real.hasLivePacket
      ? real.agentExplanation ?? summary
      : preset.agentExplanation,
  };
}

const KEY_ITEM_LIMIT = 6;

function keyItemsFromEvidence(
  facts: readonly ReviewPacketFact[],
  findings: readonly ReviewPacketFinding[],
): readonly OfficerKeyItem[] {
  const factItems = facts.map((fact) => ({
    icon: iconForFactLabel(fact.label),
    label: fact.label,
    value: fact.value,
    detail: fact.detail,
    status: fact.status,
  }));
  const findingItems = findings.map((finding) => ({
    icon: 'document' as const,
    label: finding.label,
    value: reviewStatusLabel(finding.status),
    detail: finding.detail,
    status: finding.status,
  }));
  return [...findingItems, ...factItems].slice(0, KEY_ITEM_LIMIT);
}

function iconForFactLabel(label: string): OfficerItemIcon {
  switch (label) {
    case '고객명':
      return 'person';
    case '생년월일':
      return 'calendar';
    case '국적':
    case '체류 목적':
      return 'shield';
    default:
      return 'document';
  }
}

export function buildEvidenceRows(packet: DemoReviewPacket): readonly ReviewEvidenceRow[] {
  return [
    ...packet.facts.map((fact) => factEvidenceRow(fact)),
    ...packet.findings.map((finding) => findingEvidenceRow(finding)),
  ];
}

export function reviewStatusLabel(status: OfficerItemStatus): string {
  switch (status) {
    case 'pass':
      return '정상';
    case 'risk':
      return '위험';
    case 'review':
      return '확인 필요';
    case 'baseline':
      return '기준';
    default:
      return assertNever(status);
  }
}

export function evidenceKindLabel(kind: ReviewEvidenceRow['kind']): string {
  switch (kind) {
    case 'fact':
      return '확인 정보';
    case 'finding':
      return '비교 결과';
    default:
      return assertNever(kind);
  }
}

function factEvidenceRow(fact: ReviewPacketFact): ReviewEvidenceRow {
  return {
    kind: 'fact',
    label: fact.label,
    value: fact.value,
    detail: fact.detail,
    status: fact.status,
  };
}

function findingEvidenceRow(finding: ReviewPacketFinding): ReviewEvidenceRow {
  return {
    kind: 'finding',
    label: finding.label,
    detail: finding.detail,
    status: finding.status,
  };
}

function assertNever(value: never): never {
  throw new Error(`Unhandled officer review value: ${value}`);
}
