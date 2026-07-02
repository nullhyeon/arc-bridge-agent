from pathlib import Path

from arc_bridge_agent.audit import JsonlAuditLogger
from arc_bridge_agent.workflow.graph import run_demo_case
from arc_bridge_agent.schemas import (
    DocumentType,
    OfficerReviewSummaryDraft,
    OnboardingStatus,
    RecoveryActionDraft,
    SupplementRequestDraft,
)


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


def test_graph_routes_student_case_to_supplement_and_review_packet(tmp_path: Path):
    audit = JsonlAuditLogger(tmp_path / "audit.jsonl")

    state = run_demo_case(
        "student",
        audit_logger=audit,
        reasoning_client=FakeReasoningClient(),
        banking_fixture_id="student_housing_deposit_failed",
    )

    assert state.review_packet is not None
    assert state.onboarding_status == OnboardingStatus.COMPLETED
    assert state.supplement_requests
    assert all(f.finding_type != "MISSING_REQUIRED_DOCUMENT" for f in state.validation_findings)
    assert audit.path.exists()
    assert "RULE_EVALUATED" in audit.path.read_text(encoding="utf-8")


def test_graph_runs_worker_case_and_records_officer_decision(tmp_path: Path):
    audit = JsonlAuditLogger(tmp_path / "audit.jsonl")

    state = run_demo_case(
        "foreign_worker",
        audit_logger=audit,
        reasoning_client=FakeReasoningClient(),
        banking_fixture_id="worker_salary_payer_mismatch",
    )

    assert state.selected_playbook == "foreign_worker"
    assert state.officer_decision is not None
    assert state.officer_decision.decision_type == "APPROVED_LIMITED_ACCOUNT"
    assert "OFFICER_DECISION_RECORDED" in audit.path.read_text(encoding="utf-8")
