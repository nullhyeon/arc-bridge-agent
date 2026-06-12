from __future__ import annotations

from queue import Empty
from typing import Iterator

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from arc_bridge_agent.api.dependencies import get_agent_service, get_realtime_event_broker
from arc_bridge_agent.services.agent_service import AgentService
from arc_bridge_agent.services.realtime import (
    RealtimeEventBroker,
    RealtimeSubscription,
    connected_event,
    format_sse_event,
    heartbeat_event,
)


router = APIRouter(prefix="/events")


@router.get("/officer")
def officer_event_stream(
    broker: RealtimeEventBroker = Depends(get_realtime_event_broker),
):
    subscription = broker.subscribe_officer()
    return StreamingResponse(
        _event_stream(
            subscription=subscription,
            scope="officer",
            case_id=None,
        ),
        media_type="text/event-stream",
        headers=_stream_headers(),
    )


@router.get("/customer/{case_id}")
def customer_event_stream(
    case_id: str,
    broker: RealtimeEventBroker = Depends(get_realtime_event_broker),
    service: AgentService = Depends(get_agent_service),
):
    try:
        service.repository.get_case_record(case_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="case_not_found") from exc

    subscription = broker.subscribe_customer(case_id)
    return StreamingResponse(
        _event_stream(
            subscription=subscription,
            scope="customer",
            case_id=case_id,
        ),
        media_type="text/event-stream",
        headers=_stream_headers(),
    )


def _event_stream(
    *,
    subscription: RealtimeSubscription,
    scope: str,
    case_id: str | None,
) -> Iterator[str]:
    with subscription:
        yield format_sse_event(connected_event(scope=scope, case_id=case_id))
        while True:
            try:
                event = subscription.next_event(timeout_seconds=15)
            except Empty:
                event = heartbeat_event(scope=scope, case_id=case_id)
            yield format_sse_event(event)


def _stream_headers() -> dict[str, str]:
    return {
        "Cache-Control": "no-cache",
        "Connection": "keep-alive",
        "X-Accel-Buffering": "no",
    }
