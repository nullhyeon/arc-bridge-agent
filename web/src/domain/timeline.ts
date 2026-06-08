import type { AuditEventResponse, BankingTransactionResponse, GateResponse } from '../api/types';

export type TimelineKind = 'audit' | 'gate' | 'transaction';

export interface TimelineItem {
  id: string;
  kind: TimelineKind;
  title: string;
  status: 'done' | 'active' | 'review';
  timestamp: string;
  detail: Record<string, unknown>;
}

export function buildTimeline(input: {
  auditEvents: AuditEventResponse[];
  gates: GateResponse[];
  transactions: BankingTransactionResponse[];
}): TimelineItem[] {
  const auditItems = input.auditEvents.map<TimelineItem>((event) => ({
    id: event.event_id,
    kind: 'audit',
    title: event.event_type.replaceAll('_', ' '),
    status: 'done',
    timestamp: event.created_at,
    detail: {
      actor_type: event.actor_type,
      message: event.message,
      ...event.payload_json,
    },
  }));

  const gateItems = input.gates.map<TimelineItem>((gate) => ({
    id: gate.gate_id,
    kind: 'gate',
    title: gate.gate_type.replaceAll('_', ' '),
    status: gate.status.toLowerCase() === 'pending' ? 'review' : 'done',
    timestamp: gate.created_at,
    detail: { ...gate },
  }));

  const transactionItems = input.transactions.map<TimelineItem>((transaction) => ({
    id: transaction.transaction_id,
    kind: 'transaction',
    title: `${transaction.transaction_type} ${transaction.status}`,
    status: transaction.status === 'PENDING_REVIEW' ? 'review' : 'done',
    timestamp: transaction.created_at,
    detail: {
      transaction_id: transaction.transaction_id,
      purpose_id: transaction.purpose_id,
      amount: transaction.amount,
      currency: transaction.currency,
      status: transaction.status,
      sandbox_reason_codes: transaction.sandbox_reason_codes,
      ...transaction.agent_result_json,
    },
  }));

  return [...auditItems, ...gateItems, ...transactionItems].sort((a, b) =>
    a.timestamp.localeCompare(b.timestamp),
  );
}
