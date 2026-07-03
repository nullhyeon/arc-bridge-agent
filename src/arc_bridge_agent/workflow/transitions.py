"""Single source of truth for the workflow topology.

Both the service ``WorkflowRunner`` and the LangGraph CLI demo graph are
built from these tables, so an edge changed here changes both executions
and they cannot silently drift apart.
"""

from __future__ import annotations

from arc_bridge_agent.schemas import RouteKey


ENTRY_NODE = "initialize_case"

UNCONDITIONAL_NEXT: dict[str, str | None] = {
    "initialize_case": "record_consent",
    "record_consent": "select_playbook_candidate",
    "select_playbook_candidate": "load_playbook_requirements",
    "load_playbook_requirements": "request_required_documents",
    "request_required_documents": "receive_documents",
    "receive_documents": "parse_documents",
    "parse_documents": "validate_documents",
    "validate_documents": "route_after_validation",
    "generate_supplement_request": "receive_supplement_documents",
    "receive_supplement_documents": "retrieve_policy_context",
    "retrieve_policy_context": "create_policy_grounded_assessment",
    "create_policy_grounded_assessment": "create_review_packet",
    "create_review_packet": "wait_for_officer_decision",
    "wait_for_officer_decision": "apply_officer_decision",
    "manual_review": None,
    "reject_case": None,
    "activate_limited_account_mock": "enter_settlement_mode",
    "enter_settlement_mode": "create_settlement_plan",
    "create_settlement_plan": "register_transaction_purposes",
    "register_transaction_purposes": "create_settlement_timeline",
    "create_settlement_timeline": "receive_transaction_event",
    "receive_transaction_event": "check_transaction_evidence",
    "check_transaction_evidence": "classify_transaction_exception",
    "classify_transaction_exception": "generate_recovery_action",
    "generate_recovery_action": "route_after_exception",
    "retrieve_transaction_policy_context": "create_transaction_policy_assessment",
    "create_transaction_policy_assessment": "wait_for_exception_review",
    "wait_for_exception_review": "apply_exception_decision",
    "apply_exception_decision": "update_transaction_status",
    "update_transaction_status": "receive_arc_document",
    "receive_arc_document": "parse_arc_document",
    "parse_arc_document": "create_conversion_packet",
    "create_conversion_packet": "wait_for_conversion_decision",
    "wait_for_conversion_decision": "apply_conversion_decision",
    "complete_case": None,
}

VALIDATION_NEXT = {
    RouteKey.SUPPLEMENT_REQUIRED.value: "generate_supplement_request",
    RouteKey.OFFICER_REVIEW_REQUIRED.value: "retrieve_policy_context",
    RouteKey.MANUAL_REVIEW_REQUIRED.value: "manual_review",
    RouteKey.REVIEW_READY.value: "retrieve_policy_context",
}

OFFICER_NEXT = {
    RouteKey.REQUEST_SUPPLEMENT.value: "generate_supplement_request",
    RouteKey.MANUAL_REVIEW.value: "manual_review",
    RouteKey.REJECTED.value: "reject_case",
    RouteKey.APPROVED_LIMITED_ACCOUNT.value: "activate_limited_account_mock",
}

EXCEPTION_NEXT = {
    RouteKey.TRANSACTION_NORMAL.value: "update_transaction_status",
    RouteKey.USER_SUPPLEMENT_REQUIRED.value: "update_transaction_status",
    RouteKey.OFFICER_REVIEW_REQUIRED.value: "retrieve_transaction_policy_context",
    RouteKey.MANUAL_REVIEW_REQUIRED.value: "retrieve_transaction_policy_context",
}

CONVERSION_NEXT = {
    RouteKey.CONVERSION_APPROVED.value: "complete_case",
    RouteKey.CONVERSION_SUPPLEMENT_REQUIRED.value: "generate_supplement_request",
    RouteKey.CONVERSION_MANUAL_REVIEW.value: "manual_review",
    RouteKey.CONVERSION_REJECTED.value: "reject_case",
}

# Route node -> (payload key holding the chosen route, next-node table).
CONDITIONAL_NEXT: dict[str, tuple[str, dict[str, str]]] = {
    "route_after_validation": ("validation_route", VALIDATION_NEXT),
    "apply_officer_decision": ("officer_route", OFFICER_NEXT),
    "route_after_exception": ("exception_route", EXCEPTION_NEXT),
    "apply_conversion_decision": ("conversion_route", CONVERSION_NEXT),
}
