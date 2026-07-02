import type { GateResponse, OfficerTaskItem } from '../api/types';
import type {
  ReviewPacketFact,
  ReviewPacketFinding,
  ReviewPacketPolicyRef,
  ReviewPacketStatus,
} from './reviewPackets';

type UnknownRecord = Record<string, unknown>;

export interface RealOfficerPacketData {
  readonly hasLivePacket: boolean;
  readonly customerName?: string;
  readonly workId?: string;
  readonly receivedAt?: string;
  readonly summary?: string;
  readonly decisionReasons?: readonly string[];
  readonly riskSignals?: readonly string[];
  readonly facts: readonly ReviewPacketFact[];
  readonly findings: readonly ReviewPacketFinding[];
  readonly policyRefs: readonly ReviewPacketPolicyRef[];
  readonly agentExplanation?: string;
}

export function extractRealOfficerPacket({
  gate,
  task,
  caseState,
}: {
  gate: GateResponse;
  task?: OfficerTaskItem | null;
  caseState?: UnknownRecord | null;
}): RealOfficerPacketData {
  const state = asRecord(caseState);
  const applicant = asRecord(state?.applicant);
  const packet = statePacketForGate(gate, state);
  const assessment = asRecord(packet?.policy_assessment);

  return {
    hasLivePacket: packet !== undefined,
    customerName: asNonEmptyString(applicant?.full_name) ?? asNonEmptyString(task?.customer_name),
    workId: asNonEmptyString(task?.business_id),
    receivedAt: asNonEmptyString(task?.received_at) ?? asNonEmptyString(gate.created_at),
    summary:
      packetSummary(gate, packet) ??
      asNonEmptyString(task?.summary) ??
      asNonEmptyString(gate.summary),
    decisionReasons: nonEmptyStringArray(task?.review_reasons),
    riskSignals: task ? task.risk_signals : undefined,
    facts: applicantFacts(applicant),
    findings: packetFindings(packet),
    policyRefs: assessmentPolicyRefs(assessment),
    agentExplanation:
      asNonEmptyString(assessment?.rationale) ?? asNonEmptyString(assessment?.summary),
  };
}

export function formatReceivedAtLabel(receivedAt: string): string {
  const parsed = new Date(receivedAt);
  if (Number.isNaN(parsed.getTime())) {
    return receivedAt;
  }
  const pad = (value: number) => String(value).padStart(2, '0');
  return `${parsed.getFullYear()}.${pad(parsed.getMonth() + 1)}.${pad(parsed.getDate())} ${pad(parsed.getHours())}:${pad(parsed.getMinutes())}`;
}

function statePacketForGate(gate: GateResponse, state: UnknownRecord | undefined): UnknownRecord | undefined {
  if (state === undefined) {
    return undefined;
  }
  switch (gate.gate_type) {
    case 'onboarding_officer_decision':
      return asRecord(state.review_packet);
    case 'transaction_exception_review': {
      const packets = asRecordArray(state.exception_review_packets);
      if (packets === undefined || packets.length === 0) {
        return undefined;
      }
      return (
        packets.find((packet) => asNonEmptyString(packet.packet_id) === gate.source_packet_id) ??
        packets[packets.length - 1]
      );
    }
    case 'arc_conversion_decision':
      return asRecord(state.conversion_packet);
    default:
      return undefined;
  }
}

function packetSummary(gate: GateResponse, packet: UnknownRecord | undefined): string | undefined {
  if (packet === undefined) {
    return undefined;
  }
  if (gate.gate_type === 'arc_conversion_decision') {
    return asNonEmptyString(packet.comparison_result);
  }
  return asNonEmptyString(packet.summary);
}

function applicantFacts(applicant: UnknownRecord | undefined): readonly ReviewPacketFact[] {
  if (applicant === undefined) {
    return [];
  }
  const entries: readonly { label: string; value: string | undefined }[] = [
    { label: '고객명', value: asNonEmptyString(applicant.full_name) },
    { label: '국적', value: asNonEmptyString(applicant.nationality) },
    { label: '생년월일', value: asNonEmptyString(applicant.birth_date) },
    { label: '체류 목적', value: asNonEmptyString(applicant.self_declared_purpose) },
  ];
  return entries
    .filter((entry): entry is { label: string; value: string } => entry.value !== undefined)
    .map((entry) => ({
      label: entry.label,
      value: entry.value,
      detail: '고객이 신청 시 입력한 정보입니다.',
      status: 'pass',
    }));
}

function packetFindings(packet: UnknownRecord | undefined): readonly ReviewPacketFinding[] {
  const findings = packet === undefined ? undefined : asRecordArray(packet.findings);
  if (findings === undefined) {
    return [];
  }
  return findings.map((finding) => ({
    label: asNonEmptyString(finding.finding_type) ?? '검토 항목',
    status: severityToStatus(asNonEmptyString(finding.severity)),
    detail: [asNonEmptyString(finding.message), asNonEmptyString(finding.recommended_action)]
      .filter((part): part is string => part !== undefined)
      .join(' · '),
  }));
}

function assessmentPolicyRefs(assessment: UnknownRecord | undefined): readonly ReviewPacketPolicyRef[] {
  const refs = assessment === undefined ? undefined : asRecordArray(assessment.retrieved_policy_refs);
  if (refs === undefined) {
    return [];
  }
  const checkpoints = nonEmptyStringArray(assessment?.officer_checkpoints) ?? [];
  return refs.map((ref, index) => {
    const policyId = asNonEmptyString(ref.policy_id) ?? `policy-${index + 1}`;
    const section = asNonEmptyString(ref.section);
    return {
      refId: section === undefined ? policyId : `${policyId}#${section}`,
      title: asNonEmptyString(ref.title) ?? policyId,
      excerpt: asNonEmptyString(ref.quote) ?? '',
      checkpoints,
    };
  });
}

function severityToStatus(severity: string | undefined): ReviewPacketStatus {
  return severity === 'high' ? 'risk' : 'review';
}

function asRecord(value: unknown): UnknownRecord | undefined {
  if (typeof value === 'object' && value !== null && !Array.isArray(value)) {
    return value as UnknownRecord;
  }
  return undefined;
}

function asRecordArray(value: unknown): UnknownRecord[] | undefined {
  if (!Array.isArray(value)) {
    return undefined;
  }
  const records = value.map(asRecord).filter((item): item is UnknownRecord => item !== undefined);
  return records;
}

function asNonEmptyString(value: unknown): string | undefined {
  return typeof value === 'string' && value.trim() !== '' ? value : undefined;
}

function nonEmptyStringArray(value: unknown): readonly string[] | undefined {
  if (!Array.isArray(value)) {
    return undefined;
  }
  const items = value.filter((item): item is string => typeof item === 'string' && item.trim() !== '');
  return items.length > 0 ? items : undefined;
}
