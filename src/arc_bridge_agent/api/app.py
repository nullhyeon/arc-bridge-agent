from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI

from arc_bridge_agent.config import AppConfig
from arc_bridge_agent.persistence.database import (
    DEFAULT_DATABASE_URL,
    create_database_engine,
    create_session_factory,
    initialize_database,
)
from arc_bridge_agent.persistence.repositories import ArcBridgeRepository
from arc_bridge_agent.services.agent_service import AgentService
from arc_bridge_agent.services.case_locks import CaseLockRegistry
from arc_bridge_agent.services.customer_chat_service import CustomerStatusChatService
from arc_bridge_agent.services.file_storage import LocalFileStorage
from arc_bridge_agent.services.mock_banking_service import MockBankingService
from arc_bridge_agent.services.realtime import RealtimeEventBroker

from .routes import audit, banking, cases, chat, demo, documents, events, gates, officer


def create_app(
    *,
    database_url: str = DEFAULT_DATABASE_URL,
    reasoning_client: Any | None = None,
    config: AppConfig | None = None,
    document_parser: Any | None = None,
    upload_storage_root: str | Path = Path("storage") / "uploads",
    realtime_event_broker: RealtimeEventBroker | None = None,
) -> FastAPI:
    engine = create_database_engine(database_url)
    initialize_database(engine)
    session_factory = create_session_factory(engine)
    repository = ArcBridgeRepository(session_factory)
    realtime_broker = realtime_event_broker or RealtimeEventBroker()
    case_locks = CaseLockRegistry()
    service = AgentService(
        repository=repository,
        reasoning_client=reasoning_client,
        config=config,
        document_parser=document_parser,
        file_storage=LocalFileStorage(upload_storage_root),
        realtime_event_broker=realtime_broker,
        case_locks=case_locks,
    )
    mock_banking_service = MockBankingService(
        repository=repository,
        reasoning_client=reasoning_client,
        config=config,
        realtime_event_broker=realtime_broker,
        case_locks=case_locks,
    )
    customer_chat_service = CustomerStatusChatService(
        repository=repository,
        reasoning_client=reasoning_client,
        config=config,
    )

    app = FastAPI(title="ARC Bridge Agent API")
    app.state.engine = engine
    app.state.repository = repository
    app.state.agent_service = service
    app.state.mock_banking_service = mock_banking_service
    app.state.customer_chat_service = customer_chat_service
    app.state.realtime_event_broker = realtime_broker

    app.include_router(cases.router)
    app.include_router(documents.router)
    app.include_router(banking.router)
    app.include_router(gates.router)
    app.include_router(officer.router)
    app.include_router(audit.router)
    app.include_router(demo.router)
    app.include_router(events.router)
    app.include_router(chat.router)

    return app


app = create_app()
