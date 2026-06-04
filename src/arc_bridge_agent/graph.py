from __future__ import annotations

from pathlib import Path
from typing import Any
from uuid import uuid4

from langgraph.graph import END, StateGraph

from arc_bridge_agent.audit import JsonlAuditLogger
from arc_bridge_agent.config import AppConfig
from arc_bridge_agent.graph_nodes import (
    NODE_HANDLERS,
    _conversion_route_key,
    _exception_route_key,
    _officer_route_key,
    _validation_route_key,
)
from arc_bridge_agent.sample_cases import sample_applicant
from arc_bridge_agent.schemas import CaseState, RouteKey


CONTRACT_NODE_NAMES = [
    "initialize_case",
    "record_consent",
    "select_playbook_candidate",
    "load_playbook_requirements",
    "request_required_documents",
    "receive_documents",
    "parse_documents",
    "validate_documents",
    "route_after_validation",
    "generate_supplement_request",
    "receive_supplement_documents",
    "create_review_packet",
    "wait_for_officer_decision",
    "apply_officer_decision",
    "manual_review",
    "reject_case",
    "activate_limited_account_mock",
    "enter_settlement_mode",
    "create_settlement_plan",
    "register_transaction_purposes",
    "create_settlement_timeline",
    "receive_transaction_event",
    "check_transaction_evidence",
    "classify_transaction_exception",
    "generate_recovery_action",
    "route_after_exception",
    "wait_for_exception_review",
    "apply_exception_decision",
    "update_transaction_status",
    "receive_arc_document",
    "parse_arc_document",
    "create_conversion_packet",
    "wait_for_conversion_decision",
    "apply_conversion_decision",
    "complete_case",
]


def build_onboarding_graph():
    graph = StateGraph(dict)
    for node_name in CONTRACT_NODE_NAMES:
        graph.add_node(node_name, NODE_HANDLERS[node_name])

    graph.set_entry_point("initialize_case")
    graph.add_edge("initialize_case", "record_consent")
    graph.add_edge("record_consent", "select_playbook_candidate")
    graph.add_edge("select_playbook_candidate", "load_playbook_requirements")
    graph.add_edge("load_playbook_requirements", "request_required_documents")
    graph.add_edge("request_required_documents", "receive_documents")
    graph.add_edge("receive_documents", "parse_documents")
    graph.add_edge("parse_documents", "validate_documents")
    graph.add_edge("validate_documents", "route_after_validation")
    graph.add_conditional_edges(
        "route_after_validation",
        _validation_route_key,
        {
            RouteKey.SUPPLEMENT_REQUIRED.value: "generate_supplement_request",
            RouteKey.OFFICER_REVIEW_REQUIRED.value: "create_review_packet",
            RouteKey.MANUAL_REVIEW_REQUIRED.value: "manual_review",
            RouteKey.REVIEW_READY.value: "create_review_packet",
        },
    )
    graph.add_edge("generate_supplement_request", "receive_supplement_documents")
    graph.add_edge("receive_supplement_documents", "create_review_packet")
    graph.add_edge("create_review_packet", "wait_for_officer_decision")
    graph.add_edge("wait_for_officer_decision", "apply_officer_decision")
    graph.add_conditional_edges(
        "apply_officer_decision",
        _officer_route_key,
        {
            RouteKey.REQUEST_SUPPLEMENT.value: "generate_supplement_request",
            RouteKey.MANUAL_REVIEW.value: "manual_review",
            RouteKey.REJECTED.value: "reject_case",
            RouteKey.APPROVED_LIMITED_ACCOUNT.value: "activate_limited_account_mock",
        },
    )
    graph.add_edge("manual_review", END)
    graph.add_edge("reject_case", END)
    graph.add_edge("activate_limited_account_mock", "enter_settlement_mode")
    graph.add_edge("enter_settlement_mode", "create_settlement_plan")
    graph.add_edge("create_settlement_plan", "register_transaction_purposes")
    graph.add_edge("register_transaction_purposes", "create_settlement_timeline")
    graph.add_edge("create_settlement_timeline", "receive_transaction_event")
    graph.add_edge("receive_transaction_event", "check_transaction_evidence")
    graph.add_edge("check_transaction_evidence", "classify_transaction_exception")
    graph.add_edge("classify_transaction_exception", "generate_recovery_action")
    graph.add_edge("generate_recovery_action", "route_after_exception")
    graph.add_conditional_edges(
        "route_after_exception",
        _exception_route_key,
        {
            RouteKey.TRANSACTION_NORMAL.value: "update_transaction_status",
            RouteKey.USER_SUPPLEMENT_REQUIRED.value: "update_transaction_status",
            RouteKey.OFFICER_REVIEW_REQUIRED.value: "wait_for_exception_review",
            RouteKey.MANUAL_REVIEW_REQUIRED.value: "wait_for_exception_review",
        },
    )
    graph.add_edge("wait_for_exception_review", "apply_exception_decision")
    graph.add_edge("apply_exception_decision", "update_transaction_status")
    graph.add_edge("update_transaction_status", "receive_arc_document")
    graph.add_edge("receive_arc_document", "parse_arc_document")
    graph.add_edge("parse_arc_document", "create_conversion_packet")
    graph.add_edge("create_conversion_packet", "wait_for_conversion_decision")
    graph.add_edge("wait_for_conversion_decision", "apply_conversion_decision")
    graph.add_conditional_edges(
        "apply_conversion_decision",
        _conversion_route_key,
        {
            RouteKey.CONVERSION_APPROVED.value: "complete_case",
            RouteKey.CONVERSION_SUPPLEMENT_REQUIRED.value: "generate_supplement_request",
            RouteKey.CONVERSION_MANUAL_REVIEW.value: "manual_review",
            RouteKey.CONVERSION_REJECTED.value: "reject_case",
        },
    )
    graph.add_edge("complete_case", END)
    return graph.compile()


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
    }
    result = build_onboarding_graph().invoke(payload)
    return CaseState.model_validate(result["state"])
