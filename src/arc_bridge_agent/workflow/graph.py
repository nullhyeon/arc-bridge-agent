from __future__ import annotations

from pathlib import Path
from typing import Any
from uuid import uuid4

from langgraph.graph import END, StateGraph

from arc_bridge_agent.audit import JsonlAuditLogger
from arc_bridge_agent.config import AppConfig
from arc_bridge_agent.sample_cases import sample_applicant
from arc_bridge_agent.schemas import CaseState
from arc_bridge_agent.workflow.registry import CONTRACT_NODE_NAMES, NODE_HANDLERS
from arc_bridge_agent.workflow.transitions import (
    CONDITIONAL_NEXT,
    ENTRY_NODE,
    UNCONDITIONAL_NEXT,
)


def build_onboarding_graph():
    # The graph is generated from the same transition tables the service
    # WorkflowRunner walks, so the CLI demo cannot drift from the API path.
    graph = StateGraph(dict)
    for node_name in CONTRACT_NODE_NAMES:
        graph.add_node(node_name, NODE_HANDLERS[node_name])

    graph.set_entry_point(ENTRY_NODE)
    for node_name, next_node in UNCONDITIONAL_NEXT.items():
        graph.add_edge(node_name, END if next_node is None else next_node)
    for node_name, (payload_key, next_by_route) in CONDITIONAL_NEXT.items():
        graph.add_conditional_edges(node_name, _payload_route_reader(payload_key), dict(next_by_route))
    return graph.compile()


def _payload_route_reader(payload_key: str):
    def read_route(payload: dict[str, Any]) -> str:
        return payload[payload_key]

    return read_route


def run_demo_case(
    playbook_id: str,
    *,
    audit_logger: JsonlAuditLogger | None = None,
    config: AppConfig | None = None,
    reasoning_client: Any | None = None,
    banking_fixture_id: str | None = None,
) -> CaseState:
    audit_logger = audit_logger or JsonlAuditLogger(Path("data") / "audit_events.jsonl")
    if reasoning_client is None:
        config = config or AppConfig.from_env()
    initial_state = CaseState(
        case_id=f"case-{playbook_id}-{uuid4().hex[:8]}",
        applicant=sample_applicant(playbook_id),
    )
    payload = {
        "state": initial_state.model_dump(mode="json"),
        "playbook_id": playbook_id,
        "audit_logger": audit_logger,
        "config": config,
        "reasoning_client": reasoning_client,
        "banking_fixture_id": banking_fixture_id,
        # The CLI demo has no officer console, so it explicitly opts into
        # demo decisions at the human gates. The API runtime never sets this.
        "demo_auto_decisions": True,
    }
    result = build_onboarding_graph().invoke(payload)
    return CaseState.model_validate(result["state"])
