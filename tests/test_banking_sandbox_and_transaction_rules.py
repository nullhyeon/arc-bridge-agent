import pytest

from arc_bridge_agent.banking import BankingSandbox
from arc_bridge_agent.playbooks import load_playbook
from arc_bridge_agent.rules import RuleEngine
from arc_bridge_agent.schemas import RouteKey, TransactionSandboxResult


def test_banking_sandbox_exposes_required_fixture_ids():
    sandbox = BankingSandbox()

    assert set(sandbox.list_fixtures()) == {
        "student_housing_deposit_failed",
        "student_tuition_success",
        "worker_salary_payer_mismatch",
        "worker_overseas_remittance_missing_purpose",
    }


def test_banking_sandbox_rejects_playbook_id_as_fixture_id():
    sandbox = BankingSandbox()

    with pytest.raises(ValueError, match="Unknown banking fixture"):
        sandbox.create_transaction_event("student", case_id="case-001")


@pytest.mark.parametrize(
    ("fixture_id", "playbook_id", "purpose_id", "sandbox_result", "expected_route"),
    [
        (
            "student_housing_deposit_failed",
            "student",
            "housing_deposit",
            TransactionSandboxResult.FAILED,
            RouteKey.OFFICER_REVIEW_REQUIRED,
        ),
        (
            "student_tuition_success",
            "student",
            "tuition",
            TransactionSandboxResult.SUCCESS,
            RouteKey.TRANSACTION_NORMAL,
        ),
        (
            "worker_salary_payer_mismatch",
            "foreign_worker",
            "salary_receipt",
            TransactionSandboxResult.PENDING_REVIEW,
            RouteKey.OFFICER_REVIEW_REQUIRED,
        ),
        (
            "worker_overseas_remittance_missing_purpose",
            "foreign_worker",
            "overseas_remittance",
            TransactionSandboxResult.PENDING_REVIEW,
            RouteKey.USER_SUPPLEMENT_REQUIRED,
        ),
    ],
)
def test_banking_fixture_routes_match_rule_engine(
    fixture_id: str,
    playbook_id: str,
    purpose_id: str,
    sandbox_result: TransactionSandboxResult,
    expected_route: RouteKey,
):
    sandbox = BankingSandbox()
    event = sandbox.create_transaction_event(fixture_id, case_id="case-001")
    playbook = load_playbook(playbook_id)

    result = RuleEngine().classify_transaction_exception(playbook, event.model_dump(mode="json"))

    assert event.case_id == "case-001"
    assert event.playbook_id == playbook_id
    assert event.purpose_id == purpose_id
    assert event.sandbox_fixture_id == fixture_id
    assert event.sandbox_result == sandbox_result
    assert result.default_route == expected_route
