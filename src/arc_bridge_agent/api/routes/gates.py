from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Body, Depends

from arc_bridge_agent.api.dependencies import get_agent_service
from arc_bridge_agent.api.routes._errors import handle_service_call
from arc_bridge_agent.services.agent_service import AgentService


router = APIRouter()


@router.get("/cases/{case_id}/gates")
def list_gates(
    case_id: str,
    service: AgentService = Depends(get_agent_service),
):
    return handle_service_call(lambda: service.list_gates(case_id=case_id))


@router.post("/cases/{case_id}/gates/{gate_id}/decisions")
def submit_gate_decision(
    case_id: str,
    gate_id: str,
    decision_payload: dict[str, Any] = Body(...),
    mode: str = "auto",
    service: AgentService = Depends(get_agent_service),
):
    return handle_service_call(
        lambda: service.resolve_gate(
            case_id=case_id,
            gate_id=gate_id,
            decision_payload=decision_payload,
            mode=mode,
        )
    )
