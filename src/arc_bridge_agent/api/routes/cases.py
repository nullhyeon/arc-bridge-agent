from __future__ import annotations

from fastapi import APIRouter, Depends, status

from arc_bridge_agent.api.dependencies import get_agent_service
from arc_bridge_agent.api.routes._errors import handle_service_call
from arc_bridge_agent.api.schemas import CaseCreateRequest
from arc_bridge_agent.services.agent_service import AgentService


router = APIRouter()


@router.post("/cases", status_code=status.HTTP_201_CREATED)
def create_case(
    request: CaseCreateRequest,
    service: AgentService = Depends(get_agent_service),
):
    return handle_service_call(
        lambda: service.create_case(
            playbook_id=request.playbook_id,
            applicant=request.applicant,
        )
    )


@router.get("/cases/{case_id}")
def get_case(
    case_id: str,
    service: AgentService = Depends(get_agent_service),
):
    return handle_service_call(lambda: service.get_case_detail(case_id=case_id))


@router.post("/cases/{case_id}/run")
def run_case(
    case_id: str,
    service: AgentService = Depends(get_agent_service),
):
    return handle_service_call(lambda: service.run_case(case_id=case_id))
