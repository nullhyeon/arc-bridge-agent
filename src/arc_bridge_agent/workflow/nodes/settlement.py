from __future__ import annotations

from typing import Any
from uuid import uuid4

from arc_bridge_agent.banking import BankingSandbox
from arc_bridge_agent.rules import RuleEngine
from arc_bridge_agent.schemas import (
    ExceptionDecision,
    ExceptionReviewDecision,
    ExceptionReviewPacket,
    OnboardingStatus,
    RecoveryAction,
    RouteKey,
)
from arc_bridge_agent.settlement import SettlementService
from arc_bridge_agent.workflow.context import audit, case, llm, playbook, save
from arc_bridge_agent.workflow.routes import route_after_exception_decision


def enter_settlement_mode(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    if state.limited_account is None:
        raise RuntimeError("Limited account must be active before settlement mode.")
    state.onboarding_status = OnboardingStatus.SETTLEMENT_MODE_ACTIVE
    audit(
        payload,
        state,
        event_type="SETTLEMENT_MODE_ENTERED",
        actor_type="agent",
        message="Entered 8-week settlement mode",
    )
    return save(payload, state)


def create_settlement_plan(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    state.settlement_plan = SettlementService().create_settlement_plan(
        case_id=state.case_id,
        playbook=playbook(payload),
    )
    audit(
        payload,
        state,
        event_type="SETTLEMENT_PLAN_CREATED",
        actor_type="agent",
        message="Created settlement plan",
        audit_payload=state.settlement_plan,
    )
    return save(payload, state)


def register_transaction_purposes(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    if state.settlement_plan:
        for purpose in state.settlement_plan.transaction_purposes:
            audit(
                payload,
                state,
                event_type="TRANSACTION_PURPOSE_REGISTERED",
                actor_type="agent",
                message=f"Registered transaction purpose {purpose.purpose_id}",
                audit_payload=purpose,
            )
    return save(payload, state)


def create_settlement_timeline(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    audit(
        payload,
        state,
        event_type="SETTLEMENT_TIMELINE_CREATED",
        actor_type="agent",
        message="Created settlement timeline",
        audit_payload={"timeline": [item.model_dump(mode="json") for item in state.settlement_plan.timeline]}
        if state.settlement_plan
        else {},
    )
    return save(payload, state)


def receive_transaction_event(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    sandbox = BankingSandbox()
    fixture_id = payload.get("banking_fixture_id")
    event = (
        sandbox.create_transaction_event(fixture_id, case_id=state.case_id)
        if fixture_id
        else sandbox.create_default_event(payload["playbook_id"], case_id=state.case_id)
    )
    state.transaction_events.append(event)
    audit(
        payload,
        state,
        event_type="TRANSACTION_EVENT_RECEIVED",
        actor_type="banking_sandbox",
        message="Received Banking Sandbox transaction event",
        audit_payload=event,
    )
    return save(payload, state)


def check_transaction_evidence(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    event = state.transaction_events[-1]
    check = SettlementService().check_transaction_evidence(playbook=playbook(payload), event=event)
    state.transaction_evidence_checks.append(check)
    audit(
        payload,
        state,
        event_type="TRANSACTION_EVIDENCE_CHECKED",
        actor_type="rule_engine",
        message="Checked transaction evidence",
        audit_payload=check,
    )
    return save(payload, state)


def classify_transaction_exception(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    event = state.transaction_events[-1]
    result = RuleEngine().classify_transaction_exception(playbook(payload), event.model_dump(mode="json"))
    state.transaction_exception_results.append(result)
    audit(
        payload,
        state,
        event_type="TRANSACTION_EXCEPTION_CLASSIFIED",
        actor_type="rule_engine",
        message="Classified sandbox transaction event",
        audit_payload=result,
    )
    return save(payload, state)


def generate_recovery_action(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    result = state.transaction_exception_results[-1]
    draft = llm(payload).generate_recovery_explanation(
        case_id=state.case_id,
        risk_signals=result.risk_signals,
        actions=result.recommended_actions,
        playbook=playbook(payload),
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
    audit(
        payload,
        state,
        event_type="RECOVERY_ACTION_GENERATED",
        actor_type="llm",
        message="Generated recovery action draft",
        audit_payload=draft,
    )
    return save(payload, state)


def route_after_exception(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    result = state.transaction_exception_results[-1]
    route = RouteKey(result.default_route)
    payload["exception_route"] = route.value
    audit(
        payload,
        state,
        event_type="EXCEPTION_ROUTED",
        actor_type="agent",
        message=f"Routed transaction exception to {route.value}",
        audit_payload={"route": route.value, "transaction_id": result.transaction_id},
    )
    return save(payload, state)


def create_exception_review_packet(
    payload: dict[str, Any],
    *,
    include_demo_decision: bool,
) -> dict[str, Any]:
    state = case(payload)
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
    if include_demo_decision:
        payload["pending_exception_decision"] = ExceptionReviewDecision(
            decision_id=f"exception-decision-{uuid4().hex[:8]}",
            case_id=state.case_id,
            event_id=packet.event_id,
            decision=ExceptionDecision.APPROVE_EXCEPTION,
            officer_notes="Demo officer approved exception recovery path.",
        ).model_dump(mode="json")
    audit(
        payload,
        state,
        event_type="EXCEPTION_REVIEW_PACKET_CREATED",
        actor_type="agent",
        message="Created transaction exception review packet",
        audit_payload=packet,
    )
    return save(payload, state)


def wait_for_exception_review(payload: dict[str, Any]) -> dict[str, Any]:
    return create_exception_review_packet(payload, include_demo_decision=True)


def apply_exception_decision(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    if "pending_exception_decision" not in payload:
        raise RuntimeError("Exception review decision is required before resolving an exception.")
    decision = ExceptionReviewDecision.model_validate(payload["pending_exception_decision"])
    state.exception_review_decisions.append(decision)
    audit(
        payload,
        state,
        event_type="EXCEPTION_DECISION_RECORDED",
        actor_type="officer",
        message="Recorded exception review decision",
        audit_payload=decision,
    )
    return save(payload, state)


def update_transaction_status(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    result = state.transaction_exception_results[-1]
    route = route_after_exception_decision(
        RouteKey(result.default_route),
        state.exception_review_decisions[-1] if state.exception_review_decisions else None,
    )
    if state.settlement_plan:
        state.settlement_plan = SettlementService().update_transaction_status(
            plan=state.settlement_plan,
            purpose_id=result.purpose_id or "",
            route=route,
        )
    audit(
        payload,
        state,
        event_type="TRANSACTION_STATUS_UPDATED",
        actor_type="agent",
        message="Updated transaction purpose status",
        audit_payload={"route": route.value, "purpose_id": result.purpose_id},
    )
    return save(payload, state)
