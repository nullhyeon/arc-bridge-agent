from pathlib import Path

from arc_bridge_agent.audit import JsonlAuditLogger
from arc_bridge_agent.graph import run_demo_case
from arc_bridge_agent.schemas import OnboardingStatus


def test_graph_routes_student_case_to_supplement_and_review_packet(tmp_path: Path):
    audit = JsonlAuditLogger(tmp_path / "audit.jsonl")

    state = run_demo_case("student", audit_logger=audit)

    assert state.review_packet is not None
    assert state.onboarding_status in {
        OnboardingStatus.REVIEW_READY,
        OnboardingStatus.SETTLEMENT_MODE_ACTIVE,
        OnboardingStatus.ARC_CONVERSION_READY,
        OnboardingStatus.COMPLETED,
    }
    assert any(f.finding_type == "MISSING_REQUIRED_DOCUMENT" for f in state.validation_findings)
    assert audit.path.exists()
    assert "RULE_EVALUATED" in audit.path.read_text(encoding="utf-8")


def test_graph_runs_worker_case_and_records_officer_decision(tmp_path: Path):
    audit = JsonlAuditLogger(tmp_path / "audit.jsonl")

    state = run_demo_case("foreign_worker", audit_logger=audit)

    assert state.selected_playbook == "foreign_worker"
    assert state.officer_decision is not None
    assert state.officer_decision.decision_type == "APPROVED_LIMITED_ACCOUNT"
    assert "OFFICER_DECISION_RECORDED" in audit.path.read_text(encoding="utf-8")

