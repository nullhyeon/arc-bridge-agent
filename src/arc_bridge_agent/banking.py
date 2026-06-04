from __future__ import annotations

from copy import deepcopy
from typing import Any

from arc_bridge_agent.schemas import DocumentType, TransactionEvent, TransactionEventType, TransactionSandboxResult


FIXTURES: dict[str, dict[str, Any]] = {
    "student_housing_deposit_failed": {
        "event_id": "student-tx-housing-001",
        "transaction_id": "student-tx-housing-001",
        "playbook_id": "student",
        "purpose_id": "housing_deposit",
        "purpose": "housing_deposit",
        "event_type": TransactionEventType.TRANSFER,
        "amount": 8_000_000,
        "currency": "KRW",
        "limit": 3_000_000,
        "payee_name": "Kim Minho",
        "expected_payee_name": "Park Jisoo",
        "recipient_name": "Kim Minho",
        "expected_recipient_name": "Park Jisoo",
        "payer_name": "ZHANG WEI",
        "sandbox_fixture_id": "student_housing_deposit_failed",
        "sandbox_result": TransactionSandboxResult.FAILED,
        "sandbox_reason_codes": ["LIMIT_EXCEEDED", "PAYEE_MISMATCH", "MISSING_EVIDENCE"],
        "raw_payload_ref": "banking_sandbox:student_housing_deposit_failed",
        "evidence_document_types": [],
    },
    "student_tuition_success": {
        "event_id": "student-tx-tuition-001",
        "transaction_id": "student-tx-tuition-001",
        "playbook_id": "student",
        "purpose_id": "tuition",
        "purpose": "tuition",
        "event_type": TransactionEventType.TRANSFER,
        "amount": 3_500_000,
        "currency": "KRW",
        "limit": 5_000_000,
        "payee_name": "Jeonbuk Global University",
        "expected_payee_name": "Jeonbuk Global University",
        "recipient_name": "Jeonbuk Global University",
        "expected_recipient_name": "Jeonbuk Global University",
        "payer_name": "ZHANG WEI",
        "sandbox_fixture_id": "student_tuition_success",
        "sandbox_result": TransactionSandboxResult.SUCCESS,
        "sandbox_reason_codes": [],
        "raw_payload_ref": "banking_sandbox:student_tuition_success",
        "evidence_document_types": [DocumentType.TUITION_INVOICE, DocumentType.ADMISSION_LETTER],
    },
    "worker_salary_payer_mismatch": {
        "event_id": "worker-tx-salary-001",
        "transaction_id": "worker-tx-salary-001",
        "playbook_id": "foreign_worker",
        "purpose_id": "salary_receipt",
        "purpose": "salary_receipt",
        "event_type": TransactionEventType.DEPOSIT,
        "amount": 2_700_000,
        "currency": "KRW",
        "limit": 3_000_000,
        "payee_name": "Maria Santos",
        "payer_name": "Unknown Payroll Services",
        "expected_payer_name": "JB Mobility",
        "sandbox_fixture_id": "worker_salary_payer_mismatch",
        "sandbox_result": TransactionSandboxResult.PENDING_REVIEW,
        "sandbox_reason_codes": ["SALARY_PAYER_MISMATCH"],
        "raw_payload_ref": "banking_sandbox:worker_salary_payer_mismatch",
        "evidence_document_types": [DocumentType.EMPLOYMENT_CONTRACT, DocumentType.WORKPLACE_CONFIRMATION],
    },
    "worker_overseas_remittance_missing_purpose": {
        "event_id": "worker-tx-remit-001",
        "transaction_id": "worker-tx-remit-001",
        "playbook_id": "foreign_worker",
        "purpose_id": "overseas_remittance",
        "purpose": "overseas_remittance",
        "event_type": TransactionEventType.REMITTANCE,
        "amount": 1_500_000,
        "currency": "KRW",
        "limit": 3_000_000,
        "payee_name": "Santos Family",
        "payer_name": "Maria Santos",
        "sandbox_fixture_id": "worker_overseas_remittance_missing_purpose",
        "sandbox_result": TransactionSandboxResult.PENDING_REVIEW,
        "sandbox_reason_codes": ["PURPOSE_REQUIRED"],
        "raw_payload_ref": "banking_sandbox:worker_overseas_remittance_missing_purpose",
        "evidence_document_types": [DocumentType.EMPLOYMENT_CONTRACT],
    },
}


DEFAULT_FIXTURE_BY_PLAYBOOK = {
    "student": "student_housing_deposit_failed",
    "foreign_worker": "worker_overseas_remittance_missing_purpose",
}


class BankingSandbox:
    def list_fixtures(self) -> list[str]:
        return sorted(FIXTURES)

    def create_transaction_event(self, fixture_id: str, case_id: str | None = None) -> TransactionEvent:
        if fixture_id not in FIXTURES:
            return self.create_default_event(fixture_id, case_id=case_id or "case-demo")
        payload = deepcopy(FIXTURES[fixture_id])
        payload["case_id"] = case_id or "case-demo"
        return TransactionEvent(**payload)

    def create_default_event(self, playbook_id: str, case_id: str) -> TransactionEvent:
        fixture_id = DEFAULT_FIXTURE_BY_PLAYBOOK.get(playbook_id)
        if not fixture_id:
            raise ValueError(f"No default banking fixture for playbook: {playbook_id}")
        return self.create_transaction_event(fixture_id, case_id=case_id)
