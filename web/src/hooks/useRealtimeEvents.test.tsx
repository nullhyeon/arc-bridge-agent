import { act, renderHook } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { RealtimeEventPayload } from '../api/types';
import { FakeEventSource, resetFakeEventSources } from '../testUtils/fakeEventSource';
import { useRealtimeEvents } from './useRealtimeEvents';

describe('useRealtimeEvents', () => {
  beforeEach(() => {
    resetFakeEventSources();
    vi.stubGlobal('EventSource', FakeEventSource);
  });

  it('opens an EventSource, parses selected events, and closes on unmount', () => {
    const receivedEvents: RealtimeEventPayload[] = [];

    const { unmount } = renderHook(() => useRealtimeEvents({
      enabled: true,
      eventTypes: ['officer_task_created'],
      onEvent: (event) => receivedEvents.push(event),
      url: '/api/events/officer',
    }));

    expect(FakeEventSource.instances).toHaveLength(1);
    expect(FakeEventSource.instances[0].url).toBe('/api/events/officer');

    act(() => {
      FakeEventSource.instances[0].emit('officer_task_created', {
        event_id: 'event-1',
        event_type: 'officer_task_created',
        scope: 'officer',
        case_id: 'case-1',
        gate_id: 'gate-1',
        reason: 'human_gate_created',
        created_at: '2026-06-12T00:00:00+00:00',
      });
    });

    expect(receivedEvents).toEqual([
      expect.objectContaining({
        event_id: 'event-1',
        event_type: 'officer_task_created',
        case_id: 'case-1',
        gate_id: 'gate-1',
      }),
    ]);

    unmount();

    expect(FakeEventSource.instances[0].closed).toBe(true);
  });

  it('does not open a stream when disabled or missing a url', () => {
    type HookProps = { enabled: boolean; url?: string };
    const initialProps: HookProps = { enabled: false, url: '/api/events/customer/case-1' };
    const { rerender } = renderHook(
      ({ enabled, url }: HookProps) => useRealtimeEvents({
        enabled,
        eventTypes: ['case_updated'],
        onEvent: vi.fn(),
        url,
      }),
      { initialProps },
    );

    expect(FakeEventSource.instances).toHaveLength(0);

    rerender({ enabled: true, url: undefined });

    expect(FakeEventSource.instances).toHaveLength(0);
  });
});
