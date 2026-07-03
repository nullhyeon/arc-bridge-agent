from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from arc_bridge_agent.config import AppConfig
from arc_bridge_agent.persistence.repositories import (
    ArcBridgeRepository,
    SqliteAuditLogger,
    record_to_dict,
)
from arc_bridge_agent.schemas import CaseState, OnboardingStatus, RouteKey
from arc_bridge_agent.services.realtime import RealtimePublisher, publish_officer_task_created
from arc_bridge_agent.workflow.context import case, save
from arc_bridge_agent.workflow.nodes.settlement import create_exception_review_packet
from arc_bridge_agent.workflow.registry import NODE_HANDLERS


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

GATE_SPECS = {
    "wait_for_officer_decision": {
        "gate_type": "onboarding_officer_decision",
        "resume_node": "apply_officer_decision",
    },
    "wait_for_exception_review": {
        "gate_type": "transaction_exception_review",
        "resume_node": "apply_exception_decision",
    },
    "wait_for_conversion_decision": {
        "gate_type": "arc_conversion_decision",
        "resume_node": "apply_conversion_decision",
    },
}


@dataclass
class WorkflowRunResult:
    case_id: str
    playbook_id: str
    run_status: str
    onboarding_status: str
    current_node: str | None
    next_node: str | None
    gate: dict[str, Any] | None = None

    def model_dump(self) -> dict[str, Any]:
        return {
            "case_id": self.case_id,
            "playbook_id": self.playbook_id,
            "run_status": self.run_status,
            "onboarding_status": self.onboarding_status,
            "current_node": self.current_node,
            "next_node": self.next_node,
            "gate": self.gate,
        }


class WorkflowRunner:
    def __init__(
        self,
        *,
        repository: ArcBridgeRepository,
        reasoning_client: Any | None = None,
        config: AppConfig | None = None,
        realtime_event_broker: RealtimePublisher | None = None,
    ):
        self.repository = repository
        self.reasoning_client = reasoning_client
        self.config = config
        self.realtime_event_broker = realtime_event_broker

    def run_until_gate_or_done(
        self,
        *,
        case_id: str,
        playbook_id: str,
        start_node: str,
        banking_fixture_id: str | None = None,
        decision_payload_key: str | None = None,
        decision_payload: dict[str, Any] | None = None,
        stop_before_nodes: set[str] | None = None,
    ) -> WorkflowRunResult:
        state = self.repository.get_case_state(case_id)
        payload = self._runtime_payload(
            state=state,
            playbook_id=playbook_id,
            banking_fixture_id=banking_fixture_id,
        )
        if decision_payload_key and decision_payload is not None:
            payload[decision_payload_key] = decision_payload

        stop_before_nodes = stop_before_nodes or set()
        node = start_node
        try:
            while node is not None:
                if node in stop_before_nodes:
                    return self._pause_before_node(
                        node=node,
                        payload=payload,
                        playbook_id=playbook_id,
                    )
                if self._should_stop_for_gate(node, payload):
                    return self._stop_for_gate(node=node, payload=payload, playbook_id=playbook_id)

                payload = NODE_HANDLERS[node](payload)
                state = case(payload)
                next_node = self._next_node(node, payload)
                run_status = self._run_status_for_state(state, next_node)
                self.repository.update_case_progress(
                    state=state,
                    playbook_id=playbook_id,
                    run_status=run_status,
                    current_node=node,
                    next_node=next_node,
                    payload_json=self._payload_json(payload),
                )
                if next_node is None:
                    return self._result(
                        state=state,
                        playbook_id=playbook_id,
                        run_status=run_status,
                        current_node=node,
                        next_node=None,
                    )
                node = next_node
        except Exception:
            failed_state = case(payload)
            # Record the failed node as next_node (current_node == next_node
            # marks a failure) so a retry resumes there instead of replaying
            # nodes that already committed their side effects.
            self.repository.update_case_progress(
                state=failed_state,
                playbook_id=playbook_id,
                run_status="failed",
                current_node=node,
                next_node=node,
                payload_json=self._payload_json(payload),
            )
            raise

        state = case(payload)
        return self._result(
            state=state,
            playbook_id=playbook_id,
            run_status="completed",
            current_node=None,
            next_node=None,
        )

    def _pause_before_node(
        self,
        *,
        node: str,
        payload: dict[str, Any],
        playbook_id: str,
    ) -> WorkflowRunResult:
        state = case(payload)
        self.repository.update_case_progress(
            state=state,
            playbook_id=playbook_id,
            run_status="paused",
            current_node=None,
            next_node=node,
            payload_json=self._payload_json(payload),
        )
        return self._result(
            state=state,
            playbook_id=playbook_id,
            run_status="paused",
            current_node=None,
            next_node=node,
        )

    def _runtime_payload(
        self,
        *,
        state: CaseState,
        playbook_id: str,
        banking_fixture_id: str | None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "state": state.model_dump(mode="json"),
            "playbook_id": playbook_id,
            "audit_logger": SqliteAuditLogger(self.repository),
            "policy_repository": self.repository,
            "banking_fixture_id": banking_fixture_id,
        }
        if self.reasoning_client is not None:
            payload["reasoning_client"] = self.reasoning_client
        else:
            payload["config"] = self.config or AppConfig.from_env()
        return payload

    def _should_stop_for_gate(self, node: str, payload: dict[str, Any]) -> bool:
        if node not in GATE_SPECS:
            return False
        required_decision_key = {
            "wait_for_officer_decision": "pending_officer_decision",
            "wait_for_exception_review": "pending_exception_decision",
            "wait_for_conversion_decision": "pending_conversion_decision",
        }[node]
        return required_decision_key not in payload

    def _stop_for_gate(
        self,
        *,
        node: str,
        payload: dict[str, Any],
        playbook_id: str,
    ) -> WorkflowRunResult:
        if node == "wait_for_exception_review":
            payload = create_exception_review_packet(payload, include_demo_decision=False)
        elif node == "wait_for_officer_decision":
            state = case(payload)
            state.onboarding_status = OnboardingStatus.OFFICER_DECISION_PENDING
            payload = save(payload, state)

        state = case(payload)
        spec = GATE_SPECS[node]
        gate = self.repository.create_gate(
            case_id=state.case_id,
            gate_type=spec["gate_type"],
            source_node=node,
            resume_node=spec["resume_node"],
            source_packet_id=self._source_packet_id(node, state),
            summary=self._gate_summary(node, state),
        )
        self.repository.update_case_progress(
            state=state,
            playbook_id=playbook_id,
            run_status="waiting_human",
            current_node=node,
            next_node=spec["resume_node"],
            payload_json=self._payload_json(payload),
        )
        publish_officer_task_created(
            self.realtime_event_broker,
            case_id=state.case_id,
            gate_id=gate.gate_id,
            gate_type=gate.gate_type,
        )
        return self._result(
            state=state,
            playbook_id=playbook_id,
            run_status="waiting_human",
            current_node=node,
            next_node=spec["resume_node"],
            gate=record_to_dict(gate),
        )

    def _next_node(self, node: str, payload: dict[str, Any]) -> str | None:
        if node == "route_after_validation":
            return VALIDATION_NEXT[payload["validation_route"]]
        if node == "apply_officer_decision":
            return OFFICER_NEXT[payload["officer_route"]]
        if node == "route_after_exception":
            return EXCEPTION_NEXT[payload["exception_route"]]
        if node == "apply_conversion_decision":
            return CONVERSION_NEXT[payload["conversion_route"]]
        return UNCONDITIONAL_NEXT[node]

    def _run_status_for_state(self, state: CaseState, next_node: str | None) -> str:
        if next_node is not None:
            return "running"
        if state.onboarding_status in {
            OnboardingStatus.COMPLETED,
            OnboardingStatus.REJECTED,
            OnboardingStatus.MANUAL_REVIEW,
        }:
            return "completed"
        return "failed"

    def _source_packet_id(self, node: str, state: CaseState) -> str | None:
        if node == "wait_for_officer_decision" and state.review_packet:
            return state.review_packet.packet_id
        if node == "wait_for_exception_review" and state.exception_review_packets:
            return state.exception_review_packets[-1].packet_id
        if node == "wait_for_conversion_decision" and state.conversion_packet:
            return state.conversion_packet.packet_id
        return None

    def _gate_summary(self, node: str, state: CaseState) -> str:
        if node == "wait_for_officer_decision" and state.review_packet:
            return state.review_packet.summary
        if node == "wait_for_exception_review" and state.exception_review_packets:
            return state.exception_review_packets[-1].summary
        if node == "wait_for_conversion_decision" and state.conversion_packet:
            return state.conversion_packet.comparison_result
        return "Human decision required."

    def _payload_json(self, payload: dict[str, Any]) -> dict[str, Any]:
        return {
            key: value
            for key, value in payload.items()
            if key
            not in {
                "state",
                "audit_logger",
                "config",
                "reasoning_client",
                "policy_repository",
                "policy_embedding_client",
            }
        }

    def _result(
        self,
        *,
        state: CaseState,
        playbook_id: str,
        run_status: str,
        current_node: str | None,
        next_node: str | None,
        gate: dict[str, Any] | None = None,
    ) -> WorkflowRunResult:
        return WorkflowRunResult(
            case_id=state.case_id,
            playbook_id=playbook_id,
            run_status=run_status,
            onboarding_status=state.onboarding_status.value,
            current_node=current_node,
            next_node=next_node,
            gate=gate,
        )
