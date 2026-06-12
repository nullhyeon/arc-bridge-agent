import { useEffect } from 'react';
import type { RealtimeEventPayload, RealtimeEventType } from '../api/types';

export interface UseRealtimeEventsOptions {
  enabled?: boolean;
  eventTypes: readonly RealtimeEventType[];
  onEvent: (event: RealtimeEventPayload) => void;
  url?: string;
}

export function useRealtimeEvents({
  enabled = true,
  eventTypes,
  onEvent,
  url,
}: UseRealtimeEventsOptions) {
  const eventTypesKey = eventTypes.join('|');

  useEffect(() => {
    if (!enabled || !url || typeof EventSource === 'undefined') return;

    const source = new EventSource(url);
    const eventNames = eventTypesKey.split('|').filter(isRealtimeEventType);
    const handleEvent = (event: MessageEvent<string>) => {
      const payload = realtimePayloadFromMessage(event);
      if (payload) {
        onEvent(payload);
      }
    };

    for (const eventName of eventNames) {
      source.addEventListener(eventName, handleEvent);
    }

    return () => {
      for (const eventName of eventNames) {
        source.removeEventListener(eventName, handleEvent);
      }
      source.close();
    };
  }, [enabled, eventTypesKey, onEvent, url]);
}

function realtimePayloadFromMessage(event: MessageEvent<string>): RealtimeEventPayload | undefined {
  let value: unknown;
  try {
    value = JSON.parse(event.data);
  } catch {
    return undefined;
  }
  if (!isRecord(value) || !isRealtimeEventType(value.event_type)) return undefined;
  if (typeof value.event_id !== 'string' || typeof value.scope !== 'string') return undefined;
  if (typeof value.created_at !== 'string') return undefined;

  return {
    event_id: value.event_id,
    event_type: value.event_type,
    scope: value.scope,
    case_id: optionalString(value.case_id),
    gate_id: optionalString(value.gate_id),
    gate_type: optionalString(value.gate_type),
    account_id: optionalString(value.account_id),
    transaction_id: optionalString(value.transaction_id),
    reason: optionalString(value.reason),
    created_at: value.created_at,
  };
}

function isRealtimeEventType(value: unknown): value is RealtimeEventType {
  return (
    value === 'connected' ||
    value === 'heartbeat' ||
    value === 'officer_task_created' ||
    value === 'officer_task_resolved' ||
    value === 'case_updated' ||
    value === 'banking_updated'
  );
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null;
}

function optionalString(value: unknown): string | null | undefined {
  if (value === null || value === undefined) return value;
  return typeof value === 'string' ? value : undefined;
}
