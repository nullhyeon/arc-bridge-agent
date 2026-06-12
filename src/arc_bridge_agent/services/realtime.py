from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from queue import Empty, Full, Queue
from threading import RLock
from typing import Callable, Protocol
from uuid import uuid4


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True, slots=True)
class RealtimeEvent:
    event_id: str
    event_type: str
    scope: str
    case_id: str | None = None
    gate_id: str | None = None
    gate_type: str | None = None
    account_id: str | None = None
    transaction_id: str | None = None
    reason: str | None = None
    created_at: datetime = field(default_factory=utc_now)

    def payload(self) -> dict[str, str | None]:
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "scope": self.scope,
            "case_id": self.case_id,
            "gate_id": self.gate_id,
            "gate_type": self.gate_type,
            "account_id": self.account_id,
            "transaction_id": self.transaction_id,
            "reason": self.reason,
            "created_at": self.created_at.isoformat(),
        }


class RealtimePublisher(Protocol):
    def publish(self, event: RealtimeEvent) -> None:
        pass


class RealtimeSubscription:
    def __init__(
        self,
        *,
        queue: Queue[RealtimeEvent],
        unsubscribe: Callable[[Queue[RealtimeEvent]], None],
    ):
        self._queue = queue
        self._unsubscribe = unsubscribe
        self._closed = False

    def next_event(self, *, timeout_seconds: int) -> RealtimeEvent:
        return self._queue.get(timeout=timeout_seconds)

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._unsubscribe(self._queue)

    def __enter__(self) -> RealtimeSubscription:
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.close()


class RealtimeEventBroker:
    def __init__(self):
        self._lock = RLock()
        self._officer_subscribers: list[Queue[RealtimeEvent]] = []
        self._customer_subscribers: dict[str, list[Queue[RealtimeEvent]]] = {}

    def subscribe_officer(self) -> RealtimeSubscription:
        queue: Queue[RealtimeEvent] = Queue(maxsize=100)
        with self._lock:
            self._officer_subscribers.append(queue)
        return RealtimeSubscription(queue=queue, unsubscribe=self._unsubscribe_officer)

    def subscribe_customer(self, case_id: str) -> RealtimeSubscription:
        queue: Queue[RealtimeEvent] = Queue(maxsize=100)
        with self._lock:
            self._customer_subscribers.setdefault(case_id, []).append(queue)
        return RealtimeSubscription(
            queue=queue,
            unsubscribe=lambda subscriber: self._unsubscribe_customer(case_id, subscriber),
        )

    def publish(self, event: RealtimeEvent) -> None:
        with self._lock:
            officer_subscribers = list(self._officer_subscribers)
            customer_subscribers = (
                list(self._customer_subscribers.get(event.case_id, []))
                if event.case_id is not None
                else []
            )
        if event.scope == "officer":
            self._deliver(event, officer_subscribers)
        elif event.scope == "customer":
            self._deliver(event, customer_subscribers)

    def _unsubscribe_officer(self, subscriber: Queue[RealtimeEvent]) -> None:
        with self._lock:
            if subscriber in self._officer_subscribers:
                self._officer_subscribers.remove(subscriber)

    def _unsubscribe_customer(self, case_id: str, subscriber: Queue[RealtimeEvent]) -> None:
        with self._lock:
            subscribers = self._customer_subscribers.get(case_id)
            if not subscribers:
                return
            if subscriber in subscribers:
                subscribers.remove(subscriber)
            if not subscribers:
                self._customer_subscribers.pop(case_id, None)

    def _deliver(self, event: RealtimeEvent, subscribers: list[Queue[RealtimeEvent]]) -> None:
        for subscriber in subscribers:
            try:
                subscriber.put_nowait(event)
            except Full:
                try:
                    subscriber.get_nowait()
                except Empty:
                    pass
                subscriber.put_nowait(event)


def connected_event(*, scope: str, case_id: str | None = None) -> RealtimeEvent:
    return RealtimeEvent(
        event_id=f"realtime-{uuid4().hex[:8]}",
        event_type="connected",
        scope=scope,
        case_id=case_id,
        reason="stream_connected",
    )


def heartbeat_event(*, scope: str, case_id: str | None = None) -> RealtimeEvent:
    return RealtimeEvent(
        event_id=f"realtime-{uuid4().hex[:8]}",
        event_type="heartbeat",
        scope=scope,
        case_id=case_id,
        reason="stream_heartbeat",
    )


def format_sse_event(event: RealtimeEvent) -> str:
    data = json.dumps(event.payload(), ensure_ascii=False, separators=(",", ":"))
    return f"id: {event.event_id}\nevent: {event.event_type}\ndata: {data}\n\n"


def publish_officer_task_created(
    publisher: RealtimePublisher | None,
    *,
    case_id: str,
    gate_id: str,
    gate_type: str,
) -> None:
    if publisher is None:
        return
    publisher.publish(
        RealtimeEvent(
            event_id=f"realtime-{uuid4().hex[:8]}",
            event_type="officer_task_created",
            scope="officer",
            case_id=case_id,
            gate_id=gate_id,
            gate_type=gate_type,
            reason="human_gate_created",
        )
    )
    publish_case_updated(publisher, case_id=case_id, reason="human_gate_created")


def publish_officer_task_resolved(
    publisher: RealtimePublisher | None,
    *,
    case_id: str,
    gate_id: str,
    gate_type: str,
) -> None:
    if publisher is None:
        return
    publisher.publish(
        RealtimeEvent(
            event_id=f"realtime-{uuid4().hex[:8]}",
            event_type="officer_task_resolved",
            scope="officer",
            case_id=case_id,
            gate_id=gate_id,
            gate_type=gate_type,
            reason="human_gate_resolved",
        )
    )
    publish_case_updated(publisher, case_id=case_id, reason="human_gate_resolved")


def publish_case_updated(
    publisher: RealtimePublisher | None,
    *,
    case_id: str,
    reason: str,
) -> None:
    if publisher is None:
        return
    publisher.publish(
        RealtimeEvent(
            event_id=f"realtime-{uuid4().hex[:8]}",
            event_type="case_updated",
            scope="customer",
            case_id=case_id,
            reason=reason,
        )
    )


def publish_banking_updated(
    publisher: RealtimePublisher | None,
    *,
    case_id: str,
    account_id: str | None = None,
    transaction_id: str | None = None,
    reason: str,
) -> None:
    if publisher is None:
        return
    publisher.publish(
        RealtimeEvent(
            event_id=f"realtime-{uuid4().hex[:8]}",
            event_type="banking_updated",
            scope="customer",
            case_id=case_id,
            account_id=account_id,
            transaction_id=transaction_id,
            reason=reason,
        )
    )
