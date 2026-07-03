from __future__ import annotations

from typing import Any
from uuid import uuid4

from arc_bridge_agent.config import AppConfig
from arc_bridge_agent.llm import EvidenceReasoningClient
from arc_bridge_agent.persistence.models import BankingAccountRecord, BankingTransactionRecord
from arc_bridge_agent.persistence.repositories import ArcBridgeRepository
from arc_bridge_agent.playbooks import load_playbook
from arc_bridge_agent.policy_rag import OpenAIEmbeddingClient, TransactionPolicyRagService
from arc_bridge_agent.rules import RuleEngine
from arc_bridge_agent.schemas import (
    DocumentType,
    ExceptionReviewPacket,
    LimitedAccountState,
    OnboardingStatus,
    PlaybookConfig,
    PolicyGroundedAssessment,
    RouteKey,
    TransactionEvent,
    TransactionEventType,
    TransactionExceptionResult,
    TransactionSandboxResult,
)
from arc_bridge_agent.services.case_locks import CaseLockRegistry
from arc_bridge_agent.services.realtime import (
    RealtimePublisher,
    publish_banking_updated,
    publish_officer_task_created,
)


BANKING_SUCCESS = "SUCCESS"
BANKING_PENDING_REVIEW = "PENDING_REVIEW"
AGENT_REVIEW_NORMAL = "NORMAL"
AGENT_REVIEW_REQUIRED = "REVIEW_REQUIRED"
DEFAULT_TRANSFER_LIMIT = 3_000_000


class BankingConflictError(Exception):
    pass


class MockBankingService:
    def __init__(
        self,
        *,
        repository: ArcBridgeRepository,
        reasoning_client: Any | None = None,
        config: AppConfig | None = None,
        realtime_event_broker: RealtimePublisher | None = None,
        case_locks: CaseLockRegistry | None = None,
    ):
        self.repository = repository
        self.reasoning_client = reasoning_client
        self.config = config
        self.rules = RuleEngine()
        self.realtime_event_broker = realtime_event_broker
        self.case_locks = case_locks or CaseLockRegistry()

    def create_limited_account(self, *, case_id: str) -> dict[str, Any]:
        with self.case_locks.hold(case_id):
            return self._create_limited_account_locked(case_id=case_id)

    def _create_limited_account_locked(self, *, case_id: str) -> dict[str, Any]:
        case_record = self.repository.get_case_record(case_id)
        state = self.repository.get_case_state(case_id)
        # The workflow may already have issued the account at gate approval;
        # return it instead of minting a second account id for the case.
        if state.limited_account is not None:
            try:
                existing = self.repository.get_banking_account(state.limited_account.account_id)
                return self._account_response(existing)
            except KeyError:
                pass
        account = self.repository.create_banking_account(
            case_id=case_id,
            daily_transfer_limit=DEFAULT_TRANSFER_LIMIT,
        )
        state.limited_account = LimitedAccountState(
            account_id=account.account_id,
            status=account.status,
            daily_transfer_limit=account.daily_transfer_limit,
        )
        state.onboarding_status = OnboardingStatus.LIMITED_ACCOUNT_ACTIVE
        self.repository.update_case_progress(
            state=state,
            playbook_id=case_record.playbook_id,
            run_status=case_record.run_status,
            current_node=case_record.current_node,
            next_node=case_record.next_node,
            payload_json={"playbook_id": case_record.playbook_id},
        )
        publish_banking_updated(
            self.realtime_event_broker,
            case_id=case_id,
            account_id=account.account_id,
            reason="limited_account_created",
        )
        return self._account_response(account)

    def get_account(self, *, account_id: str) -> dict[str, Any]:
        return self._account_response(self.repository.get_banking_account(account_id))

    def create_deposit(
        self,
        *,
        account_id: str,
        amount: int,
        currency: str = "KRW",
        purpose_id: str | None = None,
        payer_name: str | None = None,
        expected_payer_name: str | None = None,
    ) -> dict[str, Any]:
        case_id = self.repository.get_banking_account(account_id).case_id
        with self.case_locks.hold(case_id):
            return self._create_deposit_locked(
                account_id=account_id,
                amount=amount,
                currency=currency,
                purpose_id=purpose_id,
                payer_name=payer_name,
                expected_payer_name=expected_payer_name,
            )

    def _create_deposit_locked(
        self,
        *,
        account_id: str,
        amount: int,
        currency: str,
        purpose_id: str | None,
        payer_name: str | None,
        expected_payer_name: str | None,
    ) -> dict[str, Any]:
        account = self.repository.get_banking_account(account_id)
        case_record, playbook = self._case_and_playbook(account.case_id)
        self._validate_purpose(playbook, purpose_id)
        transaction_id = f"bank-tx-{uuid4().hex[:8]}"
        reason_codes = self._deposit_reason_codes(
            purpose_id=purpose_id,
            payer_name=payer_name,
            expected_payer_name=expected_payer_name,
        )
        event = self.transaction_to_event(
            transaction_id=transaction_id,
            account=account,
            playbook_id=case_record.playbook_id,
            transaction_type=TransactionEventType.DEPOSIT,
            amount=amount,
            currency=currency,
            purpose_id=purpose_id,
            counterparty_name=payer_name,
            expected_counterparty_name=expected_payer_name,
            sandbox_result=TransactionSandboxResult.PENDING_REVIEW
            if reason_codes
            else TransactionSandboxResult.SUCCESS,
            sandbox_reason_codes=reason_codes,
            evidence_document_types=self._default_evidence_for_deposit(playbook, purpose_id),
        )
        result = self._classify_banking_event(
            playbook=playbook,
            event=event,
            purpose_id=purpose_id,
        )
        is_normal = RouteKey(result.default_route) == RouteKey.TRANSACTION_NORMAL
        policy_assessment = None
        if not is_normal:
            policy_assessment = self._transaction_policy_assessment(
                case_record=case_record,
                playbook=playbook,
                event=event,
                result=result,
            )
        agent_result = self._agent_result_json(
            result=result,
            playbook=playbook,
            case_id=account.case_id,
            policy_assessment=policy_assessment,
        )
        balance_before = account.balance
        balance_after = balance_before + amount if is_normal else balance_before
        status = BANKING_SUCCESS if is_normal else BANKING_PENDING_REVIEW
        review_status = AGENT_REVIEW_NORMAL if is_normal else AGENT_REVIEW_REQUIRED

        # A risky deposit is held for officer review like a risky transfer:
        # the balance stays untouched until the exception gate is resolved.
        if not is_normal:
            gate = self._create_transaction_exception_gate(
                case_record=case_record,
                event=event,
                result=result,
                policy_assessment=policy_assessment,
            )
            agent_result["gate"] = gate

        transaction = self.repository.create_banking_transaction(
            transaction_id=transaction_id,
            account_id=account.account_id,
            case_id=account.case_id,
            transaction_type=TransactionEventType.DEPOSIT.value,
            purpose_id=purpose_id,
            amount=amount,
            currency=currency,
            counterparty_name=payer_name,
            expected_counterparty_name=expected_payer_name,
            status=status,
            agent_review_status=review_status,
            balance_before=balance_before,
            balance_after=balance_after,
            sandbox_result=status,
            sandbox_reason_codes=reason_codes,
            gate_packet_id=None if is_normal else gate["source_packet_id"],
            event_json=event.model_dump(mode="json"),
            agent_result_json=agent_result,
            update_account_balance=is_normal,
        )
        if is_normal:
            self._append_agent_transaction(
                case_record=case_record,
                event=event,
                result=result,
            )
        publish_banking_updated(
            self.realtime_event_broker,
            case_id=account.case_id,
            account_id=account.account_id,
            transaction_id=transaction.transaction_id,
            reason="deposit_created",
        )
        return self._transaction_response(transaction)

    def create_transfer(
        self,
        *,
        account_id: str,
        amount: int,
        currency: str,
        purpose_id: str,
        payee_name: str,
        expected_payee_name: str | None = None,
        evidence_document_types: list[DocumentType] | None = None,
    ) -> dict[str, Any]:
        case_id = self.repository.get_banking_account(account_id).case_id
        with self.case_locks.hold(case_id):
            return self._create_transfer_locked(
                account_id=account_id,
                amount=amount,
                currency=currency,
                purpose_id=purpose_id,
                payee_name=payee_name,
                expected_payee_name=expected_payee_name,
                evidence_document_types=evidence_document_types,
            )

    def _create_transfer_locked(
        self,
        *,
        account_id: str,
        amount: int,
        currency: str,
        purpose_id: str,
        payee_name: str,
        expected_payee_name: str | None,
        evidence_document_types: list[DocumentType] | None,
    ) -> dict[str, Any]:
        account = self.repository.get_banking_account(account_id)
        case_record, playbook = self._case_and_playbook(account.case_id)
        self._validate_purpose(playbook, purpose_id)
        if account.balance < amount:
            raise BankingConflictError("insufficient_funds")
        evidence = evidence_document_types or []
        transaction_id = f"bank-tx-{uuid4().hex[:8]}"
        reason_codes = self._transfer_reason_codes(
            account=account,
            playbook=playbook,
            purpose_id=purpose_id,
            amount=amount,
            payee_name=payee_name,
            expected_payee_name=expected_payee_name,
            evidence_document_types=evidence,
        )
        event = self.transaction_to_event(
            transaction_id=transaction_id,
            account=account,
            playbook_id=case_record.playbook_id,
            transaction_type=TransactionEventType.TRANSFER,
            amount=amount,
            currency=currency,
            purpose_id=purpose_id,
            counterparty_name=payee_name,
            expected_counterparty_name=expected_payee_name,
            sandbox_result=TransactionSandboxResult.PENDING_REVIEW
            if reason_codes
            else TransactionSandboxResult.SUCCESS,
            sandbox_reason_codes=reason_codes,
            evidence_document_types=evidence,
        )
        result = self.rules.classify_transaction_exception(playbook, event.model_dump(mode="json"))
        is_normal = RouteKey(result.default_route) == RouteKey.TRANSACTION_NORMAL
        policy_assessment = None
        if not is_normal:
            policy_assessment = self._transaction_policy_assessment(
                case_record=case_record,
                playbook=playbook,
                event=event,
                result=result,
            )
        agent_result = self._agent_result_json(
            result=result,
            playbook=playbook,
            case_id=account.case_id,
            policy_assessment=policy_assessment,
        )
        balance_before = account.balance
        balance_after = balance_before - amount if is_normal else balance_before
        update_balance = is_normal
        status = BANKING_SUCCESS if is_normal else BANKING_PENDING_REVIEW
        review_status = AGENT_REVIEW_NORMAL if is_normal else AGENT_REVIEW_REQUIRED

        if not is_normal:
            gate = self._create_transaction_exception_gate(
                case_record=case_record,
                event=event,
                result=result,
                policy_assessment=policy_assessment,
            )
            agent_result["gate"] = gate

        transaction = self.repository.create_banking_transaction(
            transaction_id=transaction_id,
            account_id=account.account_id,
            case_id=account.case_id,
            transaction_type=TransactionEventType.TRANSFER.value,
            purpose_id=purpose_id,
            amount=amount,
            currency=currency,
            counterparty_name=payee_name,
            expected_counterparty_name=expected_payee_name,
            status=status,
            agent_review_status=review_status,
            balance_before=balance_before,
            balance_after=balance_after,
            sandbox_result=status,
            sandbox_reason_codes=reason_codes,
            gate_packet_id=None if is_normal else gate["source_packet_id"],
            event_json=event.model_dump(mode="json"),
            agent_result_json=agent_result,
            update_account_balance=update_balance,
        )
        if is_normal:
            self._append_agent_transaction(
                case_record=case_record,
                event=event,
                result=result,
            )
        publish_banking_updated(
            self.realtime_event_broker,
            case_id=account.case_id,
            account_id=account.account_id,
            transaction_id=transaction.transaction_id,
            reason="transfer_created",
        )
        return self._transaction_response(transaction)

    def list_transactions(self, *, account_id: str) -> list[dict[str, Any]]:
        self.repository.get_banking_account(account_id)
        return [
            self._transaction_response(transaction)
            for transaction in self.repository.list_banking_transactions(account_id)
        ]

    def transaction_to_event(
        self,
        *,
        transaction_id: str,
        account: BankingAccountRecord,
        playbook_id: str,
        transaction_type: TransactionEventType,
        amount: int,
        currency: str,
        purpose_id: str | None,
        counterparty_name: str | None,
        expected_counterparty_name: str | None,
        sandbox_result: TransactionSandboxResult,
        sandbox_reason_codes: list[str],
        evidence_document_types: list[DocumentType],
    ) -> TransactionEvent:
        is_deposit = transaction_type == TransactionEventType.DEPOSIT
        return TransactionEvent(
            event_id=transaction_id,
            transaction_id=transaction_id,
            case_id=account.case_id,
            playbook_id=playbook_id,
            purpose_id=purpose_id,
            purpose=purpose_id,
            event_type=transaction_type,
            amount=amount,
            currency=currency,
            limit=0
            if is_deposit
            else self._event_limit(playbook_id=playbook_id, purpose_id=purpose_id, account=account),
            payer_name=counterparty_name if is_deposit else None,
            expected_payer_name=expected_counterparty_name if is_deposit else None,
            payee_name=None if is_deposit else counterparty_name,
            expected_payee_name=None if is_deposit else expected_counterparty_name,
            recipient_name=None if is_deposit else counterparty_name,
            expected_recipient_name=None if is_deposit else expected_counterparty_name,
            sandbox_result=sandbox_result,
            sandbox_reason_codes=sandbox_reason_codes,
            raw_payload_ref=f"mock_banking:{transaction_id}",
            evidence_document_types=evidence_document_types,
        )

    def _case_and_playbook(self, case_id: str):
        case_record = self.repository.get_case_record(case_id)
        return case_record, load_playbook(case_record.playbook_id)

    def _validate_purpose(self, playbook: PlaybookConfig, purpose_id: str | None) -> None:
        if purpose_id is not None and purpose_id not in playbook.transaction_purposes:
            raise ValueError("unsupported_purpose_id")

    def _classify_banking_event(
        self,
        *,
        playbook: PlaybookConfig,
        event: TransactionEvent,
        purpose_id: str | None,
    ) -> TransactionExceptionResult:
        if purpose_id is None:
            return TransactionExceptionResult(
                transaction_id=event.transaction_id or event.event_id,
                event_id=event.event_id,
                purpose_id=purpose_id,
                default_route=RouteKey.TRANSACTION_NORMAL,
            )
        return self.rules.classify_transaction_exception(playbook, event.model_dump(mode="json"))

    def _deposit_reason_codes(
        self,
        *,
        purpose_id: str | None,
        payer_name: str | None,
        expected_payer_name: str | None,
    ) -> list[str]:
        if (
            purpose_id == "salary_receipt"
            and payer_name
            and expected_payer_name
            and self._normalized(payer_name) != self._normalized(expected_payer_name)
        ):
            return ["SALARY_PAYER_MISMATCH"]
        return []

    def _transfer_reason_codes(
        self,
        *,
        account: BankingAccountRecord,
        playbook: PlaybookConfig,
        purpose_id: str,
        amount: int,
        payee_name: str,
        expected_payee_name: str | None,
        evidence_document_types: list[DocumentType],
    ) -> list[str]:
        reason_codes: list[str] = []
        if amount > self._event_limit(
            playbook_id=playbook.playbook_id,
            purpose_id=purpose_id,
            account=account,
        ):
            reason_codes.append("LIMIT_EXCEEDED")
        if expected_payee_name and self._normalized(payee_name) != self._normalized(expected_payee_name):
            reason_codes.append("PAYEE_MISMATCH")
        required = set(playbook.transaction_purposes[purpose_id].required_evidence)
        if required - set(evidence_document_types):
            reason_codes.append("MISSING_EVIDENCE")
        return list(dict.fromkeys(reason_codes))

    def _default_evidence_for_deposit(
        self,
        playbook: PlaybookConfig,
        purpose_id: str | None,
    ) -> list[DocumentType]:
        if purpose_id is None:
            return []
        purpose = playbook.transaction_purposes.get(purpose_id)
        return list(purpose.required_evidence) if purpose else []

    def _event_limit(
        self,
        *,
        playbook_id: str,
        purpose_id: str | None,
        account: BankingAccountRecord,
    ) -> int:
        if purpose_id is not None:
            purpose = load_playbook(playbook_id).transaction_purposes.get(purpose_id)
            if purpose is not None and purpose.daily_limit_override is not None:
                return max(account.daily_transfer_limit, purpose.daily_limit_override)
        return account.daily_transfer_limit

    def _agent_result_json(
        self,
        *,
        result: TransactionExceptionResult,
        playbook: PlaybookConfig,
        case_id: str,
        policy_assessment: PolicyGroundedAssessment | None = None,
    ) -> dict[str, Any]:
        data: dict[str, Any] = {
            "route": RouteKey(result.default_route).value,
            "risk_signals": result.risk_signals,
            "recommended_actions": result.recommended_actions,
            "findings": [finding.model_dump(mode="json") for finding in result.findings],
        }
        if policy_assessment is not None:
            data["policy_assessment"] = self._policy_assessment_summary(policy_assessment)
        if result.risk_signals or result.recommended_actions:
            draft = self._reasoning_client().generate_recovery_explanation(
                case_id=case_id,
                risk_signals=result.risk_signals,
                actions=result.recommended_actions,
                playbook=playbook,
            )
            data["recovery_draft"] = draft.model_dump(mode="json")
        return data

    def _create_transaction_exception_gate(
        self,
        *,
        case_record: Any,
        event: TransactionEvent,
        result: TransactionExceptionResult,
        policy_assessment: PolicyGroundedAssessment | None,
    ) -> dict[str, Any]:
        packet = ExceptionReviewPacket(
            packet_id=f"exception-review-{uuid4().hex[:8]}",
            case_id=case_record.case_id,
            event_id=event.event_id,
            findings=result.findings,
            recommended_actions=result.recommended_actions,
            summary=policy_assessment.summary
            if policy_assessment
            else "Transaction exception requires officer review.",
            evidence_refs=[ref for finding in result.findings for ref in finding.evidence_refs],
            policy_assessment=policy_assessment,
        )
        self._append_agent_transaction(
            case_record=case_record,
            event=event,
            result=result,
            packet=packet,
            policy_assessment=policy_assessment,
        )
        gate = self.repository.create_gate(
            case_id=case_record.case_id,
            gate_type="transaction_exception_review",
            source_node="mock_banking_transfer_pre_authorization",
            resume_node="apply_exception_decision",
            source_packet_id=packet.packet_id,
            summary=packet.summary,
        )
        publish_officer_task_created(
            self.realtime_event_broker,
            case_id=case_record.case_id,
            gate_id=gate.gate_id,
            gate_type=gate.gate_type,
        )
        return {
            "gate_id": gate.gate_id,
            "gate_type": gate.gate_type,
            "status": gate.status,
            "source_packet_id": gate.source_packet_id,
        }

    def _append_agent_transaction(
        self,
        *,
        case_record: Any,
        event: TransactionEvent,
        result: TransactionExceptionResult,
        packet: ExceptionReviewPacket | None = None,
        policy_assessment: PolicyGroundedAssessment | None = None,
    ) -> None:
        state = self.repository.get_case_state(case_record.case_id)
        state.transaction_events.append(event)
        state.transaction_exception_results.append(result)
        if policy_assessment is not None and all(
            existing.assessment_id != policy_assessment.assessment_id
            for existing in state.policy_assessments
        ):
            state.policy_assessments.append(policy_assessment)
        if packet is not None:
            state.exception_review_packets.append(packet)
        self.repository.update_case_progress(
            state=state,
            playbook_id=case_record.playbook_id,
            run_status=case_record.run_status,
            current_node=case_record.current_node,
            next_node=case_record.next_node,
            payload_json={
                "playbook_id": case_record.playbook_id,
                "banking_transaction_id": event.transaction_id,
            },
        )

    def _reasoning_client(self) -> Any:
        if self.reasoning_client is not None:
            return self.reasoning_client
        return EvidenceReasoningClient(self.config or AppConfig.from_env())

    def _transaction_policy_assessment(
        self,
        *,
        case_record: Any,
        playbook: PlaybookConfig,
        event: TransactionEvent,
        result: TransactionExceptionResult,
    ) -> PolicyGroundedAssessment:
        state = self.repository.get_case_state(case_record.case_id)
        return TransactionPolicyRagService(
            repository=self.repository,
            embedding_client=self._transaction_policy_embedding_client(),
            reasoning_client=self._reasoning_client(),
        ).create_transaction_exception_assessment(
            state=state,
            playbook=playbook,
            event=event,
            exception_result=result,
        )

    def _transaction_policy_embedding_client(self) -> Any:
        if not self.repository.list_policy_chunks():
            return _NoopEmbeddingClient()
        return OpenAIEmbeddingClient(self.config or AppConfig.from_env())

    def _policy_assessment_summary(self, assessment: PolicyGroundedAssessment) -> dict[str, Any]:
        return {
            "assessment_id": assessment.assessment_id,
            "summary": assessment.summary,
            "policy_ref_ids": [ref.chunk_id for ref in assessment.retrieved_policy_refs],
            "limitations": assessment.limitations,
        }

    def _account_response(self, account: BankingAccountRecord) -> dict[str, Any]:
        return {
            "account_id": account.account_id,
            "case_id": account.case_id,
            "account_type": account.account_type,
            "status": account.status,
            "balance": account.balance,
            "currency": account.currency,
            "daily_transfer_limit": account.daily_transfer_limit,
            "created_at": account.created_at.isoformat(),
            "updated_at": account.updated_at.isoformat(),
        }

    def _transaction_response(self, transaction: BankingTransactionRecord) -> dict[str, Any]:
        return {
            "transaction_id": transaction.transaction_id,
            "account_id": transaction.account_id,
            "case_id": transaction.case_id,
            "transaction_type": transaction.transaction_type,
            "purpose_id": transaction.purpose_id,
            "amount": transaction.amount,
            "currency": transaction.currency,
            "counterparty_name": transaction.counterparty_name,
            "expected_counterparty_name": transaction.expected_counterparty_name,
            "status": transaction.status,
            "agent_review_status": transaction.agent_review_status,
            "balance_before": transaction.balance_before,
            "balance_after": transaction.balance_after,
            "sandbox_result": transaction.sandbox_result,
            "sandbox_reason_codes": transaction.sandbox_reason_codes,
            "event_json": transaction.event_json,
            "agent_result_json": transaction.agent_result_json,
            "created_at": transaction.created_at.isoformat(),
            "updated_at": transaction.updated_at.isoformat(),
        }

    def _normalized(self, value: str) -> str:
        return value.strip().lower()


class _NoopEmbeddingClient:
    model = "unavailable"

    def embed(self, text: str) -> list[float]:
        raise RuntimeError("Policy embedding client is unavailable.")
