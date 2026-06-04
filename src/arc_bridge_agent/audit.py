from __future__ import annotations

import json
from pathlib import Path
from uuid import uuid4

from pydantic import BaseModel

from arc_bridge_agent.schemas import AuditEvent


class JsonlAuditLogger:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    def log(
        self,
        *,
        case_id: str,
        event_type: str,
        actor_type: str,
        message: str,
        payload: dict | BaseModel | None = None,
    ) -> AuditEvent:
        if isinstance(payload, BaseModel):
            payload_data = payload.model_dump(mode="json")
        else:
            payload_data = payload or {}
        event = AuditEvent(
            event_id=str(uuid4()),
            case_id=case_id,
            event_type=event_type,
            actor_type=actor_type,
            message=message,
            payload=payload_data,
        )
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event.model_dump(mode="json"), ensure_ascii=False) + "\n")
        return event

