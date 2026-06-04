from __future__ import annotations

from arc_bridge_agent.schemas import DocumentType, TransactionEvent


class BankingSandbox:
    def create_transaction_event(self, playbook_id: str) -> TransactionEvent:
        if playbook_id == "student":
            return TransactionEvent(
                transaction_id="student-tx-housing-001",
                purpose="housing_deposit",
                amount=8_000_000,
                limit=3_000_000,
                recipient_name="Kim Minho",
                expected_recipient_name="Park Jisoo",
                evidence_document_types=[],
            )
        return TransactionEvent(
            transaction_id="worker-tx-remit-001",
            purpose="overseas_remittance",
            amount=2_000_000,
            limit=3_000_000,
            recipient_name="Santos Family",
            expected_recipient_name="Santos Family",
            evidence_document_types=[DocumentType.EMPLOYMENT_CONTRACT],
        )

