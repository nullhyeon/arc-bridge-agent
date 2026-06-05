from __future__ import annotations

from fastapi import Request

from arc_bridge_agent.services.agent_service import AgentService
from arc_bridge_agent.services.mock_banking_service import MockBankingService


def get_agent_service(request: Request) -> AgentService:
    return request.app.state.agent_service


def get_mock_banking_service(request: Request) -> MockBankingService:
    return request.app.state.mock_banking_service
