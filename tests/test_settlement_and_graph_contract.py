from pathlib import Path

import pytest

from arc_bridge_agent.audit import JsonlAuditLogger
from arc_bridge_agent.banking import BankingSandbox
from arc_bridge_agent.workflow.graph import run_demo_case
from arc_bridge_agent.workflow.registry import CONTRACT_NODE_NAMES, NODE_HANDLERS
from arc_bridge_agent.playbooks import load_playbook
from arc_bridge_agent.schemas import (
    ApplicantSummary,
    CaseState,
    ConversionDecision,
    DocumentType,
    ExceptionDecision,
    ExceptionReviewDecision,
    ExtractedField,
    OfficerReviewSummaryDraft,
    ParsedDocument,
    PlaybookStatus,
    RecoveryActionDraft,
    RouteKey,
    SupplementRequestDraft,
    TransactionExceptionResult,
    TransactionPurposeStatus,
)
from arc_bridge_agent.settlement import SettlementService


class FakeReasoningClient:
    def generate_supplement_request(self, *, case_id, findings, playbook, customer_language="English"):
        return SupplementRequestDraft(
            case_id=case_id,
            model="fake-model",
            confidence=0.9,
            rationale="missing documents require a supplement request",
            source_refs=[finding.finding_id for finding in findings],
            message="Please submit the missing document for officer review.",
            requested_documents=[DocumentType.RESIDENCE_PROOF],
            related_findings=[finding.finding_id for finding in findings],
        )

    def generate_officer_summary(self, *, case_id, findings, playbook):
        return OfficerReviewSummaryDraft(
            case_id=case_id,
            model="fake-model",
            confidence=0.9,
            rationale="summary based on rule findings",
            source_refs=[finding.finding_id for finding in findings],
            summary="The case has findings that require officer review.",
            officer_checkpoints=playbook.officer_checkpoints,
            finding_ids=[finding.finding_id for finding in findings],
        )

    def generate_recovery_explanation(self, *, case_id, risk_signals, actions, playbook):
        return RecoveryActionDraft(
            case_id=case_id,
            model="fake-model",
            confidence=0.9,
            rationale="actions are constrained to the playbook action set",
            source_refs=risk_signals,
            explanation="Officer review is needed for the transaction exception.",
            actions=actions,
            risk_signals=risk_signals,
        )


def test_settlement_service_builds_plan_and_checks_missing_evidence():
    playbook = load_playbook("student")
    service = SettlementService()
    plan = service.create_settlement_plan(case_id="case-1", playbook=playbook)
    event = BankingSandbox().create_transaction_event(
        "student_housing_deposit_failed",
        case_id="case-1",
    )

    evidence_check = service.check_transaction_evidence(playbook=playbook, event=event)

    assert len(plan.transaction_purposes) == 4
    housing = next(p for p in plan.transaction_purposes if p.purpose_id == "housing_deposit")
    assert housing.status == TransactionPurposeStatus.PLANNED
    assert any(item.week == 2 and item.purpose_id == "housing_deposit" for item in plan.timeline)
    assert set(evidence_check.missing_evidence) == {
        DocumentType.LEASE_CONTRACT,
        DocumentType.LANDLORD_ACCOUNT,
    }
    assert evidence_check.default_route == RouteKey.USER_SUPPLEMENT_REQUIRED


def test_graph_contract_node_names_are_registered():
    assert set(CONTRACT_NODE_NAMES) == {
        "initialize_case",
        "record_consent",
        "select_playbook_candidate",
        "load_playbook_requirements",
        "request_required_documents",
        "receive_documents",
        "parse_documents",
        "validate_documents",
        "route_after_validation",
        "retrieve_policy_context",
        "create_policy_grounded_assessment",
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
        "retrieve_transaction_policy_context",
        "create_transaction_policy_assessment",
        "wait_for_exception_review",
        "apply_exception_decision",
        "update_transaction_status",
        "receive_arc_document",
        "parse_arc_document",
        "create_conversion_packet",
        "wait_for_conversion_decision",
        "apply_conversion_decision",
        "complete_case",
    }


def test_graph_runs_student_path_with_mock_gates_and_audit(tmp_path: Path):
    audit = JsonlAuditLogger(tmp_path / "audit.jsonl")

    state = run_demo_case(
        "student",
        audit_logger=audit,
        reasoning_client=FakeReasoningClient(),
        banking_fixture_id="student_housing_deposit_failed",
    )

    assert state.selected_playbook == "student"
    assert state.limited_account is not None
    assert state.settlement_plan is not None
    assert state.transaction_events
    assert state.transaction_evidence_checks
    assert state.transaction_exception_results[-1].default_route == RouteKey.OFFICER_REVIEW_REQUIRED
    assert state.exception_review_packets
    packet = state.exception_review_packets[-1]
    assert packet.policy_assessment is not None
    assert packet.policy_assessment.assessment_context == "transaction_exception"
    assert packet.policy_assessment.transaction_id == state.transaction_exception_results[-1].transaction_id
    assert state.exception_review_decisions
    assert state.conversion_packet is not None
    assert state.conversion_decision is not None
    assert state.conversion_decision.decision == ConversionDecision.APPROVED_CONVERSION

    audit_text = audit.path.read_text(encoding="utf-8")
    assert "TRANSACTION_EVENT_RECEIVED" in audit_text
    assert "TRANSACTION_EVIDENCE_CHECKED" in audit_text
    assert "EXCEPTION_ROUTED" in audit_text
    assert "TRANSACTION_POLICY_CONTEXT_RETRIEVED" in audit_text
    assert "TRANSACTION_POLICY_ASSESSMENT_CREATED" in audit_text
    assert "EXCEPTION_DECISION_RECORDED" in audit_text
    assert "CONVERSION_DECISION_RECORDED" in audit_text


@pytest.mark.parametrize(
    ("playbook_id", "banking_fixture_id", "expected_supplement_type"),
    [
        ("student", "student_housing_deposit_failed", DocumentType.RESIDENCE_PROOF),
        ("foreign_worker", "worker_salary_payer_mismatch", DocumentType.WORKPLACE_CONFIRMATION),
    ],
)
def test_graph_revalidates_after_receiving_supplement_documents(
    tmp_path: Path,
    playbook_id: str,
    banking_fixture_id: str,
    expected_supplement_type: DocumentType,
):
    audit = JsonlAuditLogger(tmp_path / "audit.jsonl")

    state = run_demo_case(
        playbook_id,
        audit_logger=audit,
        reasoning_client=FakeReasoningClient(),
        banking_fixture_id=banking_fixture_id,
    )

    assert state.supplement_requests
    assert expected_supplement_type in {document.document_type for document in state.documents}
    assert all(
        finding.finding_type != "MISSING_REQUIRED_DOCUMENT"
        for finding in state.validation_findings
    )
    if playbook_id == "student":
        assert state.playbook_status == PlaybookStatus.NEEDS_OFFICER_CONFIRMATION
    else:
        assert state.playbook_status == PlaybookStatus.VERIFIED


def test_human_gate_nodes_reject_missing_decisions(tmp_path: Path):
    state = CaseState(
        case_id="case-gate",
        applicant=ApplicantSummary(full_name="Gate User", self_declared_purpose="study"),
    )
    payload = {
        "state": state.model_dump(mode="json"),
        "playbook_id": "student",
        "audit_logger": JsonlAuditLogger(tmp_path / "audit.jsonl"),
    }

    with pytest.raises(RuntimeError, match="Officer decision is required"):
        NODE_HANDLERS["activate_limited_account_mock"](payload.copy())

    with pytest.raises(RuntimeError, match="Exception review decision is required"):
        NODE_HANDLERS["apply_exception_decision"](payload.copy())

    with pytest.raises(RuntimeError, match="Conversion decision is required"):
        NODE_HANDLERS["complete_case"](payload.copy())


def test_wait_nodes_only_fabricate_decisions_when_demo_flag_is_set(tmp_path: Path):
    state = CaseState(
        case_id="case-gate-flag",
        applicant=ApplicantSummary(full_name="Gate User", self_declared_purpose="study"),
    )
    base_payload = {
        "state": state.model_dump(mode="json"),
        "playbook_id": "student",
        "audit_logger": JsonlAuditLogger(tmp_path / "audit.jsonl"),
    }

    # Without the CLI demo flag the wait nodes must not invent decisions.
    without_flag = NODE_HANDLERS["wait_for_officer_decision"](base_payload.copy())
    assert "pending_officer_decision" not in without_flag
    conversion_without_flag = NODE_HANDLERS["wait_for_conversion_decision"](base_payload.copy())
    assert "pending_conversion_decision" not in conversion_without_flag

    # With the flag an existing real decision is never overwritten.
    real_decision = {"decision": "REJECTED", "decision_reason": "officer said no"}
    preserved = NODE_HANDLERS["wait_for_conversion_decision"](
        {**base_payload, "demo_auto_decisions": True, "pending_conversion_decision": real_decision}
    )
    assert preserved["pending_conversion_decision"] == real_decision


def test_conversion_packet_reports_actual_arc_comparison(tmp_path: Path):
    applicant = ApplicantSummary(
        full_name="Zhang Wei",
        birth_date="2001-03-15",
        self_declared_purpose="study",
    )

    def payload_for(arc_fields: dict[str, str]):
        state = CaseState(
            case_id="case-arc-compare",
            applicant=applicant,
            arc_document=ParsedDocument(
                document_id="arc-1",
                document_type=DocumentType.ARC,
                fields=[
                    ExtractedField(
                        document_id="arc-1",
                        document_type=DocumentType.ARC,
                        field_name=field_name,
                        value=value,
                        confidence=0.9,
                        evidence_ref=f"arc-1:{field_name}",
                    )
                    for field_name, value in arc_fields.items()
                ],
                raw_text_ref="parser:arc-1",
            ),
        )
        return {
            "state": state.model_dump(mode="json"),
            "playbook_id": "student",
            "audit_logger": JsonlAuditLogger(tmp_path / "audit.jsonl"),
        }

    matched = NODE_HANDLERS["create_conversion_packet"](
        payload_for({"full_name": "ZHANG WEI", "birth_date": "2001-03-15"})
    )
    matched_packet = CaseState.model_validate(matched["state"]).conversion_packet
    assert "match the onboarding record" in matched_packet.comparison_result
    assert "full_name" in matched_packet.comparison_result

    mismatched = NODE_HANDLERS["create_conversion_packet"](payload_for({"full_name": "LI MING"}))
    mismatched_packet = CaseState.model_validate(mismatched["state"]).conversion_packet
    assert "do not fully match" in mismatched_packet.comparison_result
    assert "resolve_arc_identity_mismatch" in mismatched_packet.officer_checkpoints

    empty = NODE_HANDLERS["create_conversion_packet"](payload_for({}))
    empty_packet = CaseState.model_validate(empty["state"]).conversion_packet
    assert "No comparable identity fields" in empty_packet.comparison_result


def test_transaction_status_uses_exception_review_decision(tmp_path: Path):
    playbook = load_playbook("student")
    plan = SettlementService().create_settlement_plan(case_id="case-exception", playbook=playbook)
    state = CaseState(
        case_id="case-exception",
        applicant=ApplicantSummary(full_name="Zhang Wei", self_declared_purpose="study"),
        settlement_plan=plan,
        transaction_exception_results=[
            TransactionExceptionResult(
                transaction_id="student-tx-housing-001",
                purpose_id="housing_deposit",
                default_route=RouteKey.OFFICER_REVIEW_REQUIRED,
            )
        ],
        exception_review_decisions=[
            ExceptionReviewDecision(
                decision_id="decision-1",
                case_id="case-exception",
                event_id="student-tx-housing-001",
                decision=ExceptionDecision.REQUEST_SUPPLEMENT,
            )
        ],
    )
    payload = {
        "state": state.model_dump(mode="json"),
        "playbook_id": "student",
        "audit_logger": JsonlAuditLogger(tmp_path / "audit.jsonl"),
    }

    result = NODE_HANDLERS["update_transaction_status"](payload)
    updated_state = CaseState.model_validate(result["state"])
    housing = next(
        purpose
        for purpose in updated_state.settlement_plan.transaction_purposes
        if purpose.purpose_id == "housing_deposit"
    )

    assert housing.status == TransactionPurposeStatus.EVIDENCE_MISSING
