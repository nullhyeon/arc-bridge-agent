from __future__ import annotations

from datetime import datetime, timedelta, timezone

from arc_bridge_agent.schemas import (
    DocumentType,
    PlaybookConfig,
    RouteKey,
    SettlementPlan,
    SettlementTimelineItem,
    TransactionEvent,
    TransactionEvidenceCheck,
    TransactionPurposeState,
    TransactionPurposeStatus,
)


class SettlementService:
    def create_settlement_plan(
        self,
        *,
        case_id: str,
        playbook: PlaybookConfig,
        start_date: datetime | None = None,
    ) -> SettlementPlan:
        start = start_date or datetime.now(timezone.utc)
        purposes = [
            TransactionPurposeState(
                purpose_id=config.purpose_id,
                display_name=config.display_name,
                expected_week=config.expected_week,
                expected_amount_range=config.expected_amount_range,
                required_evidence=config.required_evidence,
                allowed_payees=config.allowed_payees,
                risk_signals=config.risk_signals,
                recovery_actions=config.recovery_actions,
                human_gate_triggers=config.human_gate_triggers,
            )
            for config in playbook.settlement_mode.transaction_purposes.values()
        ]
        return SettlementPlan(
            case_id=case_id,
            playbook_id=playbook.playbook_id,
            duration_weeks=playbook.settlement_mode.duration_weeks,
            start_date=start,
            end_date=start + timedelta(weeks=playbook.settlement_mode.duration_weeks),
            transaction_purposes=purposes,
            timeline=self.create_settlement_timeline(purposes),
        )

    def create_settlement_timeline(
        self,
        purposes: list[TransactionPurposeState],
    ) -> list[SettlementTimelineItem]:
        return [
            SettlementTimelineItem(
                week=purpose.expected_week,
                focus=f"{purpose.display_name} evidence and transaction readiness",
                purpose_id=purpose.purpose_id,
                required_evidence=purpose.required_evidence,
            )
            for purpose in sorted(purposes, key=lambda item: (item.expected_week, item.purpose_id))
        ]

    def check_transaction_evidence(
        self,
        *,
        playbook: PlaybookConfig,
        event: TransactionEvent,
        linked_documents: list[str] | None = None,
    ) -> TransactionEvidenceCheck:
        purpose_id = event.purpose_id or event.purpose or ""
        purpose_config = playbook.settlement_mode.transaction_purposes.get(purpose_id)
        required_evidence = purpose_config.required_evidence if purpose_config else []
        submitted_evidence = {
            DocumentType(value) if isinstance(value, str) else value
            for value in event.evidence_document_types
        }
        missing_evidence = [
            document_type
            for document_type in required_evidence
            if document_type not in submitted_evidence
        ]
        return TransactionEvidenceCheck(
            event_id=event.event_id,
            purpose_id=purpose_id,
            required_evidence=required_evidence,
            linked_documents=linked_documents or [],
            missing_evidence=missing_evidence,
            default_route=RouteKey.USER_SUPPLEMENT_REQUIRED
            if missing_evidence
            else RouteKey.TRANSACTION_NORMAL,
        )

    def update_transaction_status(
        self,
        *,
        plan: SettlementPlan,
        purpose_id: str,
        route: RouteKey,
    ) -> SettlementPlan:
        updated_purposes: list[TransactionPurposeState] = []
        for purpose in plan.transaction_purposes:
            if not isinstance(purpose, TransactionPurposeState) or purpose.purpose_id != purpose_id:
                updated_purposes.append(purpose)
                continue
            updated_purposes.append(
                purpose.model_copy(
                    update={"status": self._status_for_route(route)}
                )
            )
        return plan.model_copy(update={"transaction_purposes": updated_purposes})

    def _status_for_route(self, route: RouteKey) -> TransactionPurposeStatus:
        if route == RouteKey.TRANSACTION_NORMAL:
            return TransactionPurposeStatus.RESOLVED
        if route == RouteKey.USER_SUPPLEMENT_REQUIRED:
            return TransactionPurposeStatus.EVIDENCE_MISSING
        if route == RouteKey.OFFICER_REVIEW_REQUIRED:
            return TransactionPurposeStatus.WAITING_REVIEW
        if route == RouteKey.MANUAL_REVIEW_REQUIRED:
            return TransactionPurposeStatus.EXCEPTION
        return TransactionPurposeStatus.EXCEPTION
