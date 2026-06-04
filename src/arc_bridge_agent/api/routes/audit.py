from __future__ import annotations

from fastapi import APIRouter, Depends

from arc_bridge_agent.api.dependencies import get_agent_service
from arc_bridge_agent.api.routes._errors import handle_service_call
from arc_bridge_agent.services.agent_service import AgentService


router = APIRouter()


@router.get("/cases/{case_id}/audit-events")
def list_audit_events(
    case_id: str,
    service: AgentService = Depends(get_agent_service),
):
    return handle_service_call(lambda: service.list_audit_events(case_id=case_id))


@router.get("/cases/{case_id}/snapshots")
def list_snapshots(
    case_id: str,
    service: AgentService = Depends(get_agent_service),
):
    return handle_service_call(lambda: service.list_snapshots(case_id=case_id))
