from __future__ import annotations

from typing import Any
from uuid import uuid4

from arc_bridge_agent.banking import BankingSandbox
from arc_bridge_agent.policy_rag import OpenAIEmbeddingClient, TransactionPolicyRagService
from arc_bridge_agent.rules import RuleEngine
from arc_bridge_agent.schemas import (
    ExceptionDecision,
    ExceptionReviewDecision,
    ExceptionReviewPacket,
    OnboardingStatus,
    RecoveryAction,
    RetrievedPolicyRef,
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


def retrieve_transaction_policy_context(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    event = state.transaction_events[-1]
    result = state.transaction_exception_results[-1]
    retrieval = _transaction_policy_rag_service(payload).retrieve_transaction_policy_context(
        state=state,
        playbook=playbook(payload),
        event=event,
        exception_result=result,
    )
    payload["transaction_policy_retrieval_id"] = retrieval.retrieval_id
    payload["transaction_policy_query"] = retrieval.query
    payload["retrieved_transaction_policy_refs"] = [
        ref.model_dump(mode="json") for ref in retrieval.retrieved_policy_refs
    ]
    audit(
        payload,
        state,
        event_type="TRANSACTION_POLICY_CONTEXT_RETRIEVED",
        actor_type="policy_rag",
        message="Retrieved policy context for transaction exception",
        audit_payload=retrieval,
    )
    return save(payload, state)


def create_transaction_policy_assessment(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    event = state.transaction_events[-1]
    result = state.transaction_exception_results[-1]
    refs = [
        RetrievedPolicyRef.model_validate(ref)
        for ref in payload.get("retrieved_transaction_policy_refs", [])
    ]
    assessment = _transaction_policy_rag_service(payload).create_transaction_exception_assessment(
        state=state,
        playbook=playbook(payload),
        event=event,
        exception_result=result,
        policy_refs=refs,
    )
    state.policy_assessments.append(assessment)
    payload["transaction_policy_assessment_id"] = assessment.assessment_id
    audit(
        payload,
        state,
        event_type="TRANSACTION_POLICY_ASSESSMENT_CREATED",
        actor_type="policy_rag",
        message="Created policy-grounded assessment for transaction exception",
        audit_payload=assessment,
    )
    return save(payload, state)


def create_exception_review_packet(
    payload: dict[str, Any],
    *,
    include_demo_decision: bool,
) -> dict[str, Any]:
    state = case(payload)
    result = state.transaction_exception_results[-1]
    policy_assessment = _latest_transaction_policy_assessment(state, result.transaction_id)
    packet = ExceptionReviewPacket(
        packet_id=f"exception-review-{uuid4().hex[:8]}",
        case_id=state.case_id,
        event_id=result.event_id or result.transaction_id,
        findings=result.findings,
        recommended_actions=result.recommended_actions,
        summary=policy_assessment.summary
        if policy_assessment
        else "Transaction exception requires officer review.",
        evidence_refs=[ref for finding in result.findings for ref in finding.evidence_refs],
        policy_assessment=policy_assessment,
    )
    state.exception_review_packets.append(packet)
    if include_demo_decision and "pending_exception_decision" not in payload:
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
    # The demo decision only exists in the CLI flow; the API runtime stops
    # at the gate before this node and a real officer decides.
    return create_exception_review_packet(
        payload,
        include_demo_decision=bool(payload.get("demo_auto_decisions")),
    )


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


class _NoopEmbeddingClient:
    model = "unavailable"

    def embed(self, text: str) -> list[float]:
        raise RuntimeError("Policy embedding client is unavailable.")


def _transaction_policy_rag_service(payload: dict[str, Any]) -> TransactionPolicyRagService:
    return TransactionPolicyRagService(
        repository=payload.get("policy_repository"),
        embedding_client=_transaction_policy_embedding_client(payload),
        reasoning_client=llm(payload),
    )


def _transaction_policy_embedding_client(payload: dict[str, Any]) -> Any:
    if "policy_embedding_client" in payload:
        return payload["policy_embedding_client"]
    repository = payload.get("policy_repository")
    if repository is None or not repository.list_policy_chunks():
        return _NoopEmbeddingClient()
    if "config" not in payload or payload["config"] is None:
        raise RuntimeError("Transaction policy embedding requires AppConfig or policy_embedding_client.")
    return OpenAIEmbeddingClient(payload["config"])


def _latest_transaction_policy_assessment(state: Any, transaction_id: str):
    for assessment in reversed(state.policy_assessments):
        if (
            assessment.assessment_context == "transaction_exception"
            and assessment.transaction_id == transaction_id
        ):
            return assessment
    return None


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
