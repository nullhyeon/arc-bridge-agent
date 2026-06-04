from __future__ import annotations

from pathlib import Path
from typing import Any
from uuid import uuid4

from langgraph.graph import END, StateGraph

from arc_bridge_agent.audit import JsonlAuditLogger
from arc_bridge_agent.banking import BankingSandbox
from arc_bridge_agent.config import AppConfig
from arc_bridge_agent.llm import EvidenceReasoningClient
from arc_bridge_agent.playbooks import load_playbook
from arc_bridge_agent.rules import RuleEngine
from arc_bridge_agent.sample_cases import (
    sample_applicant,
    sample_documents,
    sample_supplement_documents,
)
from arc_bridge_agent.schemas import (
    CaseState,
    ConversionDecision,
    ConversionDecisionRecord,
    ConversionPacket,
    DocumentType,
    ExceptionDecision,
    ExceptionReviewDecision,
    ExceptionReviewPacket,
    LimitedAccountState,
    OfficerDecision,
    OfficerDecisionRecord,
    OnboardingStatus,
    ParsedDocument,
    PlaybookCandidate,
    PlaybookStatus,
    RecoveryAction,
    ReviewPacket,
    RouteKey,
    SupplementRequest,
)
from arc_bridge_agent.settlement import SettlementService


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


def _case(payload: dict[str, Any]) -> CaseState:
    return CaseState.model_validate(payload["state"])


def _save(payload: dict[str, Any], state: CaseState) -> dict[str, Any]:
    payload["state"] = state.model_dump(mode="json")
    return payload


def _logger(payload: dict[str, Any]) -> JsonlAuditLogger:
    return payload["audit_logger"]


def _llm(payload: dict[str, Any]) -> Any:
    if payload.get("reasoning_client") is not None:
        return payload["reasoning_client"]
    return EvidenceReasoningClient(payload["config"])


def _playbook(payload: dict[str, Any]):
    return load_playbook(payload["playbook_id"])


def _audit(
    payload: dict[str, Any],
    state: CaseState,
    *,
    event_type: str,
    actor_type: str,
    message: str,
    audit_payload: dict[str, Any] | Any | None = None,
) -> None:
    event = _logger(payload).log(
        case_id=state.case_id,
        event_type=event_type,
        actor_type=actor_type,
        message=message,
        payload=audit_payload,
    )
    state.audit_refs.append(event.event_id)


def _initialize_case(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    state.onboarding_status = OnboardingStatus.CASE_CREATED
    _audit(payload, state, event_type="CASE_INITIALIZED", actor_type="agent", message="Initialized case")
    return _save(payload, state)


def _record_consent(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    _audit(
        payload,
        state,
        event_type="CONSENT_RECORDED",
        actor_type="user",
        message="Recorded privacy and document analysis consent",
        audit_payload=state.consent,
    )
    return _save(payload, state)


def _select_playbook_candidate(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    playbook = _playbook(payload)
    state.selected_playbook = playbook.playbook_id
    state.playbook_candidate = PlaybookCandidate(
        playbook_id=playbook.playbook_id,
        confidence=0.9,
        reasons=[f"self_declared_purpose={state.applicant.self_declared_purpose}"],
    )
    _audit(
        payload,
        state,
        event_type="PLAYBOOK_CANDIDATE_SELECTED",
        actor_type="agent",
        message=f"Selected candidate playbook {playbook.playbook_id}",
        audit_payload={"playbook_version": playbook.version},
    )
    return _save(payload, state)


def _load_playbook_requirements(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    playbook = _playbook(payload)
    state.required_documents = playbook.required_documents
    _audit(
        payload,
        state,
        event_type="PLAYBOOK_REQUIREMENTS_LOADED",
        actor_type="agent",
        message="Loaded playbook requirements",
        audit_payload={"playbook_id": playbook.playbook_id, "playbook_version": playbook.version},
    )
    return _save(payload, state)


def _request_required_documents(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    state.onboarding_status = OnboardingStatus.DOCUMENTS_REQUESTED
    _audit(
        payload,
        state,
        event_type="REQUIRED_DOCUMENTS_REQUESTED",
        actor_type="agent",
        message="Requested required documents",
        audit_payload={"required_documents": [doc.document_type.value for doc in state.required_documents]},
    )
    return _save(payload, state)


def _receive_documents(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    state.documents = sample_documents(payload["playbook_id"])
    state.onboarding_status = OnboardingStatus.DOCUMENTS_UPLOADED
    _audit(
        payload,
        state,
        event_type="DOCUMENTS_RECEIVED",
        actor_type="user",
        message="Received sample documents",
        audit_payload={"documents": [doc.document_type.value for doc in state.documents]},
    )
    return _save(payload, state)


def _parse_documents(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    state.extracted_fields = [field for doc in state.documents for field in doc.fields]
    state.onboarding_status = OnboardingStatus.DOCUMENTS_PARSED
    _audit(
        payload,
        state,
        event_type="DOCUMENT_PARSED",
        actor_type="parser",
        message="Parsed documents into extracted fields",
        audit_payload={"field_count": len(state.extracted_fields)},
    )
    return _save(payload, state)


def _validate_documents(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    findings = RuleEngine().validate_documents(_playbook(payload), state.documents)
    state.validation_findings = findings
    state.onboarding_status = OnboardingStatus.VALIDATION_COMPLETED
    state.playbook_status = _playbook_status_for_findings(findings)
    _audit(
        payload,
        state,
        event_type="RULE_EVALUATED",
        actor_type="rule_engine",
        message="Validated documents against playbook rules",
        audit_payload={"findings": [finding.model_dump(mode="json") for finding in findings]},
    )
    return _save(payload, state)


def _route_after_validation(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    route = _validation_route(state)
    payload["validation_route"] = route.value
    _audit(
        payload,
        state,
        event_type="VALIDATION_ROUTED",
        actor_type="agent",
        message=f"Routed validation result to {route.value}",
        audit_payload={"route": route.value},
    )
    return _save(payload, state)


def _generate_supplement_request(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    draft = _llm(payload).generate_supplement_request(
        case_id=state.case_id,
        findings=state.validation_findings,
        playbook=_playbook(payload),
        customer_language="English",
    )
    request = SupplementRequest(
        request_id=f"supplement-{uuid4().hex[:8]}",
        message=draft.message,
        related_findings=draft.related_findings,
    )
    state.supplement_requests.append(request)
    state.onboarding_status = OnboardingStatus.SUPPLEMENT_REQUIRED
    _audit(
        payload,
        state,
        event_type="SUPPLEMENT_REQUEST_CREATED",
        actor_type="llm",
        message="Generated structured supplement request",
        audit_payload=draft,
    )
    return _save(payload, state)


def _receive_supplement_documents(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    missing_document_types = _missing_required_document_types(state)
    existing_document_types = {document.document_type for document in state.documents}
    supplement_documents = sample_supplement_documents(
        payload["playbook_id"],
        [
            document_type
            for document_type in missing_document_types
            if document_type not in existing_document_types
        ],
    )
    state.documents.extend(supplement_documents)
    _audit(
        payload,
        state,
        event_type="DOCUMENTS_RECEIVED",
        actor_type="user",
        message="Received supplement documents in demo",
        audit_payload={
            "supplement_requests": [request.request_id for request in state.supplement_requests],
            "documents": [document.document_type.value for document in supplement_documents],
        },
    )
    if supplement_documents:
        findings = RuleEngine().validate_documents(_playbook(payload), state.documents)
        state.validation_findings = findings
        state.onboarding_status = OnboardingStatus.VALIDATION_COMPLETED
        state.playbook_status = _playbook_status_for_findings(findings)
        _audit(
            payload,
            state,
            event_type="RULE_EVALUATED",
            actor_type="rule_engine",
            message="Revalidated documents after supplement intake",
            audit_payload={"findings": [finding.model_dump(mode="json") for finding in findings]},
        )
    return _save(payload, state)


def _create_review_packet(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    playbook = _playbook(payload)
    draft = _llm(payload).generate_officer_summary(
        case_id=state.case_id,
        findings=state.validation_findings,
        playbook=playbook,
    )
    packet = ReviewPacket(
        packet_id=f"review-{uuid4().hex[:8]}",
        case_id=state.case_id,
        playbook_id=playbook.playbook_id,
        playbook_version=playbook.version,
        applicant_summary=state.applicant,
        submitted_documents=[doc.document_type for doc in state.documents],
        findings=state.validation_findings,
        officer_checkpoints=draft.officer_checkpoints,
        summary=draft.summary,
        evidence_refs=[ref for finding in state.validation_findings for ref in finding.evidence_refs],
    )
    state.review_packet = packet
    state.onboarding_status = OnboardingStatus.REVIEW_READY
    _audit(
        payload,
        state,
        event_type="REVIEW_PACKET_CREATED",
        actor_type="llm",
        message="Created officer review packet",
        audit_payload={"packet": packet.model_dump(mode="json"), "llm_output": draft.model_dump(mode="json")},
    )
    return _save(payload, state)


def _wait_for_officer_decision(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    state.onboarding_status = OnboardingStatus.OFFICER_DECISION_PENDING
    payload["pending_officer_decision"] = OfficerDecisionRecord(
        decision_type=OfficerDecision.APPROVED_LIMITED_ACCOUNT,
        decision_reason="Demo officer approved limited-account sandbox activation after review.",
        reviewed_findings=[finding.finding_id for finding in state.validation_findings],
    ).model_dump(mode="json")
    return _save(payload, state)


def _apply_officer_decision(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    if "pending_officer_decision" not in payload:
        raise RuntimeError("Officer decision is required before applying onboarding decision.")
    decision = OfficerDecisionRecord.model_validate(payload["pending_officer_decision"])
    state.officer_decision = decision
    payload["officer_route"] = _route_for_officer_decision(decision).value
    _audit(
        payload,
        state,
        event_type="OFFICER_DECISION_RECORDED",
        actor_type="officer",
        message="Recorded human gate decision",
        audit_payload=decision,
    )
    return _save(payload, state)


def _manual_review(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    state.onboarding_status = OnboardingStatus.MANUAL_REVIEW
    _audit(payload, state, event_type="RULE_EVALUATED", actor_type="system", message="Case moved to manual review")
    return _save(payload, state)


def _reject_case(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    state.onboarding_status = OnboardingStatus.REJECTED
    _audit(payload, state, event_type="CASE_COMPLETED", actor_type="system", message="Case rejected")
    return _save(payload, state)


def _activate_limited_account_mock(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    if state.officer_decision is None:
        raise RuntimeError("Officer decision is required before limited-account activation.")
    state.limited_account = LimitedAccountState(
        account_id=f"limited-{uuid4().hex[:8]}",
        status="ACTIVE_MOCK",
        weekly_limit=3_000_000,
    )
    state.onboarding_status = OnboardingStatus.LIMITED_ACCOUNT_ACTIVE
    _audit(
        payload,
        state,
        event_type="LIMITED_ACCOUNT_ACTIVATED",
        actor_type="agent",
        message="Activated limited-account mock",
        audit_payload=state.limited_account,
    )
    return _save(payload, state)


def _enter_settlement_mode(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    if state.limited_account is None:
        raise RuntimeError("Limited account must be active before settlement mode.")
    state.onboarding_status = OnboardingStatus.SETTLEMENT_MODE_ACTIVE
    _audit(
        payload,
        state,
        event_type="SETTLEMENT_MODE_ENTERED",
        actor_type="agent",
        message="Entered 8-week settlement mode",
    )
    return _save(payload, state)


def _create_settlement_plan(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    state.settlement_plan = SettlementService().create_settlement_plan(
        case_id=state.case_id,
        playbook=_playbook(payload),
    )
    _audit(
        payload,
        state,
        event_type="SETTLEMENT_PLAN_CREATED",
        actor_type="agent",
        message="Created settlement plan",
        audit_payload=state.settlement_plan,
    )
    return _save(payload, state)


def _register_transaction_purposes(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    if state.settlement_plan:
        for purpose in state.settlement_plan.transaction_purposes:
            _audit(
                payload,
                state,
                event_type="TRANSACTION_PURPOSE_REGISTERED",
                actor_type="agent",
                message=f"Registered transaction purpose {purpose.purpose_id}",
                audit_payload=purpose,
            )
    return _save(payload, state)


def _create_settlement_timeline(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    _audit(
        payload,
        state,
        event_type="SETTLEMENT_TIMELINE_CREATED",
        actor_type="agent",
        message="Created settlement timeline",
        audit_payload={"timeline": [item.model_dump(mode="json") for item in state.settlement_plan.timeline]}
        if state.settlement_plan
        else {},
    )
    return _save(payload, state)


def _receive_transaction_event(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    sandbox = BankingSandbox()
    fixture_id = payload.get("banking_fixture_id")
    event = (
        sandbox.create_transaction_event(fixture_id, case_id=state.case_id)
        if fixture_id
        else sandbox.create_default_event(payload["playbook_id"], case_id=state.case_id)
    )
    state.transaction_events.append(event)
    _audit(
        payload,
        state,
        event_type="TRANSACTION_EVENT_RECEIVED",
        actor_type="banking_sandbox",
        message="Received Banking Sandbox transaction event",
        audit_payload=event,
    )
    return _save(payload, state)


def _check_transaction_evidence(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    event = state.transaction_events[-1]
    check = SettlementService().check_transaction_evidence(playbook=_playbook(payload), event=event)
    state.transaction_evidence_checks.append(check)
    _audit(
        payload,
        state,
        event_type="TRANSACTION_EVIDENCE_CHECKED",
        actor_type="rule_engine",
        message="Checked transaction evidence",
        audit_payload=check,
    )
    return _save(payload, state)


def _classify_transaction_exception(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    event = state.transaction_events[-1]
    result = RuleEngine().classify_transaction_exception(_playbook(payload), event.model_dump(mode="json"))
    state.transaction_exception_results.append(result)
    _audit(
        payload,
        state,
        event_type="TRANSACTION_EXCEPTION_CLASSIFIED",
        actor_type="rule_engine",
        message="Classified sandbox transaction event",
        audit_payload=result,
    )
    return _save(payload, state)


def _generate_recovery_action(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    result = state.transaction_exception_results[-1]
    draft = _llm(payload).generate_recovery_explanation(
        case_id=state.case_id,
        risk_signals=result.risk_signals,
        actions=result.recommended_actions,
        playbook=_playbook(payload),
    )
    if result.risk_signals or draft.actions:
        state.recovery_actions.append(
            RecoveryAction(
                action_id=f"recovery-{uuid4().hex[:8]}",
                transaction_id=result.transaction_id,
                actions=draft.actions,
                explanation=draft.explanation,
            )
        )
    _audit(
        payload,
        state,
        event_type="RECOVERY_ACTION_GENERATED",
        actor_type="llm",
        message="Generated recovery action draft",
        audit_payload=draft,
    )
    return _save(payload, state)


def _route_after_exception(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    result = state.transaction_exception_results[-1]
    route = RouteKey(result.default_route)
    payload["exception_route"] = route.value
    _audit(
        payload,
        state,
        event_type="EXCEPTION_ROUTED",
        actor_type="agent",
        message=f"Routed transaction exception to {route.value}",
        audit_payload={"route": route.value, "transaction_id": result.transaction_id},
    )
    return _save(payload, state)


def _wait_for_exception_review(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    result = state.transaction_exception_results[-1]
    packet = ExceptionReviewPacket(
        packet_id=f"exception-review-{uuid4().hex[:8]}",
        case_id=state.case_id,
        event_id=result.event_id or result.transaction_id,
        findings=result.findings,
        recommended_actions=result.recommended_actions,
        summary="Transaction exception requires officer review.",
        evidence_refs=[ref for finding in result.findings for ref in finding.evidence_refs],
    )
    state.exception_review_packets.append(packet)
    payload["pending_exception_decision"] = ExceptionReviewDecision(
        decision_id=f"exception-decision-{uuid4().hex[:8]}",
        case_id=state.case_id,
        event_id=packet.event_id,
        decision=ExceptionDecision.APPROVE_EXCEPTION,
        officer_notes="Demo officer approved exception recovery path.",
    ).model_dump(mode="json")
    _audit(
        payload,
        state,
        event_type="EXCEPTION_REVIEW_PACKET_CREATED",
        actor_type="agent",
        message="Created transaction exception review packet",
        audit_payload=packet,
    )
    return _save(payload, state)


def _apply_exception_decision(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    if "pending_exception_decision" not in payload:
        raise RuntimeError("Exception review decision is required before resolving an exception.")
    decision = ExceptionReviewDecision.model_validate(payload["pending_exception_decision"])
    state.exception_review_decisions.append(decision)
    _audit(
        payload,
        state,
        event_type="EXCEPTION_DECISION_RECORDED",
        actor_type="officer",
        message="Recorded exception review decision",
        audit_payload=decision,
    )
    return _save(payload, state)


def _update_transaction_status(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    result = state.transaction_exception_results[-1]
    route = _route_after_exception_decision(
        RouteKey(result.default_route),
        state.exception_review_decisions[-1] if state.exception_review_decisions else None,
    )
    if state.settlement_plan:
        state.settlement_plan = SettlementService().update_transaction_status(
            plan=state.settlement_plan,
            purpose_id=result.purpose_id or "",
            route=route,
        )
    _audit(
        payload,
        state,
        event_type="TRANSACTION_STATUS_UPDATED",
        actor_type="agent",
        message="Updated transaction purpose status",
        audit_payload={"route": route.value, "purpose_id": result.purpose_id},
    )
    return _save(payload, state)


def _receive_arc_document(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    state.arc_document = ParsedDocument(
        document_id="arc-1",
        document_type=DocumentType.ARC,
        fields=[],
        raw_text_ref="demo:arc-1",
    )
    _audit(payload, state, event_type="ARC_DOCUMENT_RECEIVED", actor_type="user", message="Received ARC document")
    return _save(payload, state)


def _parse_arc_document(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    _audit(payload, state, event_type="ARC_DOCUMENT_PARSED", actor_type="parser", message="Parsed ARC document")
    return _save(payload, state)


def _create_conversion_packet(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    state.conversion_packet = ConversionPacket(
        packet_id=f"conversion-{uuid4().hex[:8]}",
        case_id=state.case_id,
        comparison_result="ARC upload matched demo onboarding history; officer conversion decision required.",
        officer_checkpoints=["verify_arc_identity", "review_pre_arc_exception_history"],
    )
    state.onboarding_status = OnboardingStatus.ARC_CONVERSION_READY
    _audit(
        payload,
        state,
        event_type="CONVERSION_PACKET_CREATED",
        actor_type="agent",
        message="Created ARC conversion packet",
        audit_payload=state.conversion_packet,
    )
    return _save(payload, state)


def _wait_for_conversion_decision(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    payload["pending_conversion_decision"] = ConversionDecisionRecord(
        decision_id=f"conversion-decision-{uuid4().hex[:8]}",
        case_id=state.case_id,
        decision=ConversionDecision.APPROVED_CONVERSION,
        decision_reason="Demo officer approved ARC conversion after packet review.",
    ).model_dump(mode="json")
    return _save(payload, state)


def _apply_conversion_decision(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    if "pending_conversion_decision" not in payload:
        raise RuntimeError("Conversion decision is required before completing the case.")
    decision = ConversionDecisionRecord.model_validate(payload["pending_conversion_decision"])
    state.conversion_decision = decision
    payload["conversion_route"] = _route_for_conversion_decision(decision).value
    _audit(
        payload,
        state,
        event_type="CONVERSION_DECISION_RECORDED",
        actor_type="officer",
        message="Recorded conversion decision",
        audit_payload=decision,
    )
    return _save(payload, state)


def _complete_case(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    if state.conversion_decision is None:
        raise RuntimeError("Conversion decision is required before completing the case.")
    state.onboarding_status = OnboardingStatus.COMPLETED
    _audit(
        payload,
        state,
        event_type="CASE_COMPLETED",
        actor_type="agent",
        message="Completed demo case",
        audit_payload={"status": state.onboarding_status.value},
    )
    return _save(payload, state)


def _validation_route(state: CaseState) -> RouteKey:
    if any(finding.requires_manual_review for finding in state.validation_findings):
        return RouteKey.MANUAL_REVIEW_REQUIRED
    if any(finding.finding_type == "MISSING_REQUIRED_DOCUMENT" for finding in state.validation_findings):
        return RouteKey.SUPPLEMENT_REQUIRED
    if any(finding.requires_officer_review for finding in state.validation_findings):
        return RouteKey.OFFICER_REVIEW_REQUIRED
    return RouteKey.REVIEW_READY


def _playbook_status_for_findings(findings: list[Any]) -> PlaybookStatus:
    if not findings:
        return PlaybookStatus.VERIFIED
    if any(finding.requires_manual_review for finding in findings):
        return PlaybookStatus.MANUAL_REVIEW_REQUIRED
    if any(finding.finding_type == "MISSING_REQUIRED_DOCUMENT" for finding in findings):
        return PlaybookStatus.NEEDS_SUPPLEMENT
    if any(finding.requires_officer_review for finding in findings):
        return PlaybookStatus.NEEDS_OFFICER_CONFIRMATION
    return PlaybookStatus.MISMATCHED


def _missing_required_document_types(state: CaseState) -> list[DocumentType]:
    document_types: list[DocumentType] = []
    for finding in state.validation_findings:
        if finding.finding_type != "MISSING_REQUIRED_DOCUMENT":
            continue
        for affected_document in finding.affected_documents:
            document_types.append(DocumentType(affected_document))
    return list(dict.fromkeys(document_types))


def _validation_route_key(payload: dict[str, Any]) -> str:
    return payload["validation_route"]


def _route_for_officer_decision(decision: OfficerDecisionRecord) -> RouteKey:
    return {
        OfficerDecision.REQUEST_SUPPLEMENT: RouteKey.REQUEST_SUPPLEMENT,
        OfficerDecision.MANUAL_REVIEW: RouteKey.MANUAL_REVIEW,
        OfficerDecision.REJECTED: RouteKey.REJECTED,
        OfficerDecision.APPROVED_LIMITED_ACCOUNT: RouteKey.APPROVED_LIMITED_ACCOUNT,
    }[decision.decision_type]


def _officer_route_key(payload: dict[str, Any]) -> str:
    return payload["officer_route"]


def _exception_route_key(payload: dict[str, Any]) -> str:
    return payload["exception_route"]


def _route_for_conversion_decision(decision: ConversionDecisionRecord) -> RouteKey:
    return {
        ConversionDecision.APPROVED_CONVERSION: RouteKey.CONVERSION_APPROVED,
        ConversionDecision.REQUEST_SUPPLEMENT: RouteKey.CONVERSION_SUPPLEMENT_REQUIRED,
        ConversionDecision.MANUAL_REVIEW: RouteKey.CONVERSION_MANUAL_REVIEW,
        ConversionDecision.REJECTED: RouteKey.CONVERSION_REJECTED,
    }[decision.decision]


def _route_after_exception_decision(
    default_route: RouteKey,
    decision: ExceptionReviewDecision | None,
) -> RouteKey:
    if decision is None:
        return default_route
    return {
        ExceptionDecision.APPROVE_EXCEPTION: RouteKey.TRANSACTION_NORMAL,
        ExceptionDecision.REQUEST_SUPPLEMENT: RouteKey.USER_SUPPLEMENT_REQUIRED,
        ExceptionDecision.MANUAL_REVIEW: RouteKey.MANUAL_REVIEW_REQUIRED,
        ExceptionDecision.REJECT_TRANSACTION: RouteKey.MANUAL_REVIEW_REQUIRED,
    }[decision.decision]


def _conversion_route_key(payload: dict[str, Any]) -> str:
    return payload["conversion_route"]


NODE_HANDLERS = {
    "initialize_case": _initialize_case,
    "record_consent": _record_consent,
    "select_playbook_candidate": _select_playbook_candidate,
    "load_playbook_requirements": _load_playbook_requirements,
    "request_required_documents": _request_required_documents,
    "receive_documents": _receive_documents,
    "parse_documents": _parse_documents,
    "validate_documents": _validate_documents,
    "route_after_validation": _route_after_validation,
    "generate_supplement_request": _generate_supplement_request,
    "receive_supplement_documents": _receive_supplement_documents,
    "create_review_packet": _create_review_packet,
    "wait_for_officer_decision": _wait_for_officer_decision,
    "apply_officer_decision": _apply_officer_decision,
    "manual_review": _manual_review,
    "reject_case": _reject_case,
    "activate_limited_account_mock": _activate_limited_account_mock,
    "enter_settlement_mode": _enter_settlement_mode,
    "create_settlement_plan": _create_settlement_plan,
    "register_transaction_purposes": _register_transaction_purposes,
    "create_settlement_timeline": _create_settlement_timeline,
    "receive_transaction_event": _receive_transaction_event,
    "check_transaction_evidence": _check_transaction_evidence,
    "classify_transaction_exception": _classify_transaction_exception,
    "generate_recovery_action": _generate_recovery_action,
    "route_after_exception": _route_after_exception,
    "wait_for_exception_review": _wait_for_exception_review,
    "apply_exception_decision": _apply_exception_decision,
    "update_transaction_status": _update_transaction_status,
    "receive_arc_document": _receive_arc_document,
    "parse_arc_document": _parse_arc_document,
    "create_conversion_packet": _create_conversion_packet,
    "wait_for_conversion_decision": _wait_for_conversion_decision,
    "apply_conversion_decision": _apply_conversion_decision,
    "complete_case": _complete_case,
}
