from __future__ import annotations

from typing import Any

from arc_bridge_agent.audit import JsonlAuditLogger
from arc_bridge_agent.llm import EvidenceReasoningClient
from arc_bridge_agent.playbooks import load_playbook
from arc_bridge_agent.schemas import CaseState


def case(payload: dict[str, Any]) -> CaseState:
    return CaseState.model_validate(payload["state"])


def save(payload: dict[str, Any], state: CaseState) -> dict[str, Any]:
    payload["state"] = state.model_dump(mode="json")
    return payload


def logger(payload: dict[str, Any]) -> JsonlAuditLogger:
    return payload["audit_logger"]


def llm(payload: dict[str, Any]) -> Any:
    if payload.get("reasoning_client") is not None:
        return payload["reasoning_client"]
    return EvidenceReasoningClient(payload["config"])


def playbook(payload: dict[str, Any]):
    return load_playbook(payload["playbook_id"])


def audit(
    payload: dict[str, Any],
    state: CaseState,
    *,
    event_type: str,
    actor_type: str,
    message: str,
    audit_payload: dict[str, Any] | Any | None = None,
) -> None:
    event = logger(payload).log(
        case_id=state.case_id,
        event_type=event_type,
        actor_type=actor_type,
        message=message,
        payload=audit_payload,
    )
    state.audit_refs.append(event.event_id)

