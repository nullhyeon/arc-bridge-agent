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
from arc_bridge_agent.sample_cases import sample_applicant, sample_documents
from arc_bridge_agent.schemas import (
    CaseState,
    ConversionPacket,
    LimitedAccountState,
    OfficerDecision,
    OfficerDecisionRecord,
    OnboardingStatus,
    PlaybookCandidate,
    PlaybookStatus,
    RecoveryAction,
    ReviewPacket,
    SettlementPlan,
    SupplementRequest,
)


def build_onboarding_graph():
    graph = StateGraph(dict)
    graph.add_node("load_playbook", _load_playbook)
    graph.add_node("load_documents", _load_documents)
    graph.add_node("validate_documents", _validate_documents)
    graph.add_node("generate_supplement_request", _generate_supplement_request)
    graph.add_node("create_review_packet", _create_review_packet)
    graph.add_node("apply_officer_decision", _apply_officer_decision)
    graph.add_node("enter_settlement_mode", _enter_settlement_mode)
    graph.add_node("classify_transaction_exception", _classify_transaction_exception)
    graph.add_node("create_conversion_packet", _create_conversion_packet)
    graph.add_node("complete_case", _complete_case)

    graph.set_entry_point("load_playbook")
    graph.add_edge("load_playbook", "load_documents")
    graph.add_edge("load_documents", "validate_documents")
    graph.add_conditional_edges(
        "validate_documents",
        _route_after_validation,
        {
            "supplement": "generate_supplement_request",
            "review": "create_review_packet",
        },
    )
    graph.add_edge("generate_supplement_request", "create_review_packet")
    graph.add_edge("create_review_packet", "apply_officer_decision")
    graph.add_edge("apply_officer_decision", "enter_settlement_mode")
    graph.add_edge("enter_settlement_mode", "classify_transaction_exception")
    graph.add_edge("classify_transaction_exception", "create_conversion_packet")
    graph.add_edge("create_conversion_packet", "complete_case")
    graph.add_edge("complete_case", END)
    return graph.compile()


def run_demo_case(
    playbook_id: str,
    *,
    audit_logger: JsonlAuditLogger | None = None,
    config: AppConfig | None = None,
) -> CaseState:
    audit_logger = audit_logger or JsonlAuditLogger(Path("data") / "audit_events.jsonl")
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


def _llm(payload: dict[str, Any]) -> EvidenceReasoningClient:
    return EvidenceReasoningClient(payload["config"])


def _load_playbook(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    playbook = load_playbook(payload["playbook_id"])
    state.selected_playbook = playbook.playbook_id
    state.playbook_candidate = PlaybookCandidate(
        playbook_id=playbook.playbook_id,
        confidence=0.9,
        reasons=[f"self_declared_purpose={state.applicant.self_declared_purpose}"],
    )
    state.required_documents = playbook.required_documents
    state.onboarding_status = OnboardingStatus.DOCUMENTS_REQUESTED
    event = _logger(payload).log(
        case_id=state.case_id,
        event_type="PLAYBOOK_CANDIDATE_SELECTED",
        actor_type="agent",
        message=f"Selected candidate playbook {playbook.playbook_id}",
        payload={"playbook_version": playbook.version},
    )
    state.audit_refs.append(event.event_id)
    return _save(payload, state)


def _load_documents(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    state.documents = sample_documents(payload["playbook_id"])
    state.extracted_fields = [field for doc in state.documents for field in doc.fields]
    state.onboarding_status = OnboardingStatus.DOCUMENTS_PARSED
    event = _logger(payload).log(
        case_id=state.case_id,
        event_type="DOCUMENT_PARSED",
        actor_type="parser",
        message="Loaded parsed sample documents",
        payload={"documents": [doc.document_type.value for doc in state.documents]},
    )
    state.audit_refs.append(event.event_id)
    return _save(payload, state)


def _validate_documents(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    playbook = load_playbook(payload["playbook_id"])
    findings = RuleEngine().validate_documents(playbook, state.documents)
    state.validation_findings = findings
    state.onboarding_status = OnboardingStatus.VALIDATION_COMPLETED
    state.playbook_status = (
        PlaybookStatus.NEEDS_SUPPLEMENT if findings else PlaybookStatus.VERIFIED
    )
    event = _logger(payload).log(
        case_id=state.case_id,
        event_type="RULE_EVALUATED",
        actor_type="rule_engine",
        message="Validated documents against playbook rules",
        payload={"finding_types": [finding.finding_type for finding in findings]},
    )
    state.audit_refs.append(event.event_id)
    return _save(payload, state)


def _route_after_validation(payload: dict[str, Any]) -> str:
    state = _case(payload)
    missing = any(finding.finding_type == "MISSING_REQUIRED_DOCUMENT" for finding in state.validation_findings)
    return "supplement" if missing else "review"


def _generate_supplement_request(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    playbook = load_playbook(payload["playbook_id"])
    message = _llm(payload).generate_supplement_request(
        findings=state.validation_findings,
        playbook=playbook,
        customer_language="English",
    )
    request = SupplementRequest(
        request_id=f"supplement-{uuid4().hex[:8]}",
        message=message,
        related_findings=[finding.finding_type for finding in state.validation_findings],
    )
    state.supplement_requests.append(request)
    state.onboarding_status = OnboardingStatus.SUPPLEMENT_REQUIRED
    event = _logger(payload).log(
        case_id=state.case_id,
        event_type="SUPPLEMENT_REQUEST_CREATED",
        actor_type="llm",
        message="Generated guarded supplement request",
        payload=request,
    )
    state.audit_refs.append(event.event_id)
    return _save(payload, state)


def _create_review_packet(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    playbook = load_playbook(payload["playbook_id"])
    summary = _llm(payload).generate_officer_summary(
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
        officer_checkpoints=playbook.officer_checkpoints,
        summary=summary,
        evidence_refs=[ref for finding in state.validation_findings for ref in finding.evidence_refs],
    )
    state.review_packet = packet
    state.onboarding_status = OnboardingStatus.REVIEW_READY
    event = _logger(payload).log(
        case_id=state.case_id,
        event_type="REVIEW_PACKET_CREATED",
        actor_type="llm",
        message="Created officer review packet",
        payload=packet,
    )
    state.audit_refs.append(event.event_id)
    return _save(payload, state)


def _apply_officer_decision(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    state.officer_decision = OfficerDecisionRecord(
        decision_type=OfficerDecision.APPROVED_LIMITED_ACCOUNT,
        decision_reason="Demo officer approved limited-account sandbox activation after review.",
        reviewed_findings=[finding.finding_type for finding in state.validation_findings],
    )
    state.limited_account = LimitedAccountState(
        account_id=f"limited-{uuid4().hex[:8]}",
        status="ACTIVE_MOCK",
        weekly_limit=3_000_000,
    )
    state.onboarding_status = OnboardingStatus.LIMITED_ACCOUNT_ACTIVE
    event = _logger(payload).log(
        case_id=state.case_id,
        event_type="OFFICER_DECISION_RECORDED",
        actor_type="officer",
        message="Recorded human gate decision",
        payload=state.officer_decision,
    )
    state.audit_refs.append(event.event_id)
    return _save(payload, state)


def _enter_settlement_mode(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    playbook = load_playbook(payload["playbook_id"])
    state.settlement_plan = SettlementPlan(
        transaction_purposes=playbook.primary_transaction_purposes,
        timeline=[
            {"week": 1, "focus": "document supplement and urgent payments"},
            {"week": 4, "focus": "planned rent/salary/living expense checks"},
            {"week": 8, "focus": "ARC conversion readiness"},
        ],
    )
    state.onboarding_status = OnboardingStatus.SETTLEMENT_MODE_ACTIVE
    event = _logger(payload).log(
        case_id=state.case_id,
        event_type="SETTLEMENT_MODE_ENTERED",
        actor_type="agent",
        message="Entered 8-week settlement mode",
        payload=state.settlement_plan,
    )
    state.audit_refs.append(event.event_id)
    return _save(payload, state)


def _classify_transaction_exception(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    playbook = load_playbook(payload["playbook_id"])
    event = BankingSandbox().create_transaction_event(playbook.playbook_id)
    state.transaction_events.append(event)
    result = RuleEngine().classify_transaction_exception(playbook, event.model_dump())
    explanation = _llm(payload).generate_recovery_explanation(
        risk_signals=result.risk_signals,
        actions=result.recommended_actions,
        playbook=playbook,
    )
    if result.risk_signals:
        state.onboarding_status = OnboardingStatus.EXCEPTION_RECOVERY_REQUIRED
    state.recovery_actions.append(
        RecoveryAction(
            action_id=f"recovery-{uuid4().hex[:8]}",
            transaction_id=event.transaction_id,
            actions=result.recommended_actions,
            explanation=explanation,
        )
    )
    audit = _logger(payload).log(
        case_id=state.case_id,
        event_type="TRANSACTION_EXCEPTION_CLASSIFIED",
        actor_type="rule_engine",
        message="Classified sandbox transaction event",
        payload=result,
    )
    state.audit_refs.append(audit.event_id)
    return _save(payload, state)


def _create_conversion_packet(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    state.conversion_packet = ConversionPacket(
        packet_id=f"conversion-{uuid4().hex[:8]}",
        case_id=state.case_id,
        comparison_result="ARC upload pending in demo; packet prepared from onboarding evidence history.",
        officer_checkpoints=["verify_arc_identity", "review_pre_arc_exception_history"],
    )
    state.onboarding_status = OnboardingStatus.ARC_CONVERSION_READY
    audit = _logger(payload).log(
        case_id=state.case_id,
        event_type="CONVERSION_PACKET_CREATED",
        actor_type="agent",
        message="Created ARC conversion packet",
        payload=state.conversion_packet,
    )
    state.audit_refs.append(audit.event_id)
    return _save(payload, state)


def _complete_case(payload: dict[str, Any]) -> dict[str, Any]:
    state = _case(payload)
    state.onboarding_status = OnboardingStatus.COMPLETED
    audit = _logger(payload).log(
        case_id=state.case_id,
        event_type="CASE_COMPLETED",
        actor_type="agent",
        message="Completed demo case",
        payload={"status": state.onboarding_status.value},
    )
    state.audit_refs.append(audit.event_id)
    return _save(payload, state)

