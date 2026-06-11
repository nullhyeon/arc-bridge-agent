from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends

from arc_bridge_agent.api.dependencies import get_agent_service
from arc_bridge_agent.api.routes._errors import handle_service_call
from arc_bridge_agent.api.schemas import OfficerTasksResponse
from arc_bridge_agent.services.agent_service import AgentService


router = APIRouter()


@router.get("/officer/tasks", response_model=OfficerTasksResponse)
def list_officer_tasks(
    status: Literal["pending", "completed", "all"] = "pending",
    service: AgentService = Depends(get_agent_service),
):
    return handle_service_call(lambda: service.list_officer_tasks(status=status))
