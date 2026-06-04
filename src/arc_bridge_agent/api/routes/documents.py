from __future__ import annotations

from fastapi import APIRouter, Depends, status

from arc_bridge_agent.api.dependencies import get_agent_service
from arc_bridge_agent.api.routes._errors import handle_service_call
from arc_bridge_agent.api.schemas import DocumentCreateRequest
from arc_bridge_agent.services.agent_service import AgentService


router = APIRouter()


@router.post("/cases/{case_id}/documents", status_code=status.HTTP_201_CREATED)
def add_document(
    case_id: str,
    request: DocumentCreateRequest,
    service: AgentService = Depends(get_agent_service),
):
    return handle_service_call(
        lambda: service.add_document(case_id=case_id, document=request.document)
    )
