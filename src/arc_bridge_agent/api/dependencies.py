from __future__ import annotations

from fastapi import Request

from arc_bridge_agent.services.agent_service import AgentService
from arc_bridge_agent.services.customer_chat_service import CustomerStatusChatService
from arc_bridge_agent.services.mock_banking_service import MockBankingService
from arc_bridge_agent.services.realtime import RealtimeEventBroker


def get_agent_service(request: Request) -> AgentService:
    return request.app.state.agent_service


def get_mock_banking_service(request: Request) -> MockBankingService:
    return request.app.state.mock_banking_service


def get_customer_chat_service(request: Request) -> CustomerStatusChatService:
    return request.app.state.customer_chat_service


def get_realtime_event_broker(request: Request) -> RealtimeEventBroker:
    return request.app.state.realtime_event_broker
