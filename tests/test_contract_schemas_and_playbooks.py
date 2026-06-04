from arc_bridge_agent.playbooks import load_playbook
from arc_bridge_agent.schemas import (
    CaseState,
    DocumentType,
    RouteKey,
    SettlementStatus,
    TransactionEventType,
    TransactionPurposeStatus,
    TransactionSandboxResult,
)


def test_contract_enums_are_available_with_fixed_values():
    assert SettlementStatus.ACTIVE.value == "ACTIVE"
    assert TransactionPurposeStatus.EVIDENCE_MISSING.value == "EVIDENCE_MISSING"
    assert TransactionEventType.REMITTANCE.value == "REMITTANCE"
    assert TransactionSandboxResult.PENDING_REVIEW.value == "PENDING_REVIEW"
    assert RouteKey.USER_SUPPLEMENT_REQUIRED.value == "user_supplement_required"
    assert RouteKey.CONVERSION_APPROVED.value == "conversion_approved"


def test_case_state_separates_rule_llm_and_human_gate_results():
    fields = CaseState.model_fields

    assert "transaction_evidence_checks" in fields
    assert "transaction_exception_results" in fields
    assert "exception_review_packets" in fields
    assert "exception_review_decisions" in fields
    assert "conversion_decision" in fields


def test_student_playbook_exposes_settlement_mode_mini_policy():
    playbook = load_playbook("student")

    purpose = playbook.settlement_mode.transaction_purposes["housing_deposit"]

    assert purpose.purpose_id == "housing_deposit"
    assert purpose.expected_week == 2
    assert purpose.expected_amount_range.currency == "KRW"
    assert purpose.expected_amount_range.max >= 8_000_000
    assert DocumentType.LEASE_CONTRACT in purpose.required_evidence
    assert "limit_exceeded" in purpose.human_gate_triggers


def test_worker_playbook_exposes_remittance_mini_policy():
    playbook = load_playbook("foreign_worker")

    purpose = playbook.settlement_mode.transaction_purposes["overseas_remittance"]

    assert purpose.purpose_id == "overseas_remittance"
    assert purpose.expected_week == 6
    assert purpose.expected_amount_range.currency == "KRW"
    assert "request_remittance_purpose" in purpose.recovery_actions
    assert "missing_remittance_purpose" in purpose.human_gate_triggers
