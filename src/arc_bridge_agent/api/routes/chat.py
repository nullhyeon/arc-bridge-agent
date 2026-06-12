from __future__ import annotations

from fastapi import APIRouter, Depends

from arc_bridge_agent.api.dependencies import get_customer_chat_service
from arc_bridge_agent.api.routes._errors import handle_service_call
from arc_bridge_agent.customer_chat import (
    CustomerChatHistoryResponse,
    CustomerChatRequest,
    CustomerChatResponse,
)
from arc_bridge_agent.services.customer_chat_service import CustomerStatusChatService


router = APIRouter(prefix="/chat/customer")


@router.post("/{case_id}/messages", response_model=CustomerChatResponse)
def create_customer_chat_message(
    case_id: str,
    request: CustomerChatRequest,
    service: CustomerStatusChatService = Depends(get_customer_chat_service),
):
    return handle_service_call(
        lambda: service.create_message(case_id=case_id, message=request.message)
    )


@router.get("/{case_id}/messages", response_model=CustomerChatHistoryResponse)
def list_customer_chat_messages(
    case_id: str,
    service: CustomerStatusChatService = Depends(get_customer_chat_service),
):
    return handle_service_call(lambda: service.list_messages(case_id=case_id))
