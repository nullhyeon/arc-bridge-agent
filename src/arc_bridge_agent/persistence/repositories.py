from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from arc_bridge_agent.persistence.models import (
    AuditEventRecord,
    BankingAccountRecord,
    BankingTransactionRecord,
    CaseRecord,
    CaseSnapshotRecord,
    DocumentRecord,
    HumanGateTaskRecord,
    PolicyAssessmentRecord,
    PolicyChunkRecord,
    PolicyDocumentRecord,
    PolicyRetrievalLogRecord,
    TransactionRecord,
    utc_now,
)
from arc_bridge_agent.schemas import (
    AuditEvent,
    CaseState,
    ParsedDocument,
    PolicyDocument,
    PolicyGroundedAssessment,
    PolicyRetrievalResult,
)


class ArcBridgeRepository:
    def __init__(self, session_factory: sessionmaker[Session]):
        self.session_factory = session_factory

    def create_case(
        self,
        *,
        state: CaseState,
        playbook_id: str,
        run_status: str = "created",
        current_node: str | None = None,
        next_node: str | None = "initialize_case",
    ) -> CaseRecord:
        with self.session_factory() as session:
            record = CaseRecord(
                case_id=state.case_id,
                playbook_id=playbook_id,
                applicant_name=state.applicant.full_name,
                onboarding_status=state.onboarding_status.value,
                playbook_status=state.playbook_status.value,
                current_node=current_node,
                next_node=next_node,
                run_status=run_status,
            )
            session.add(record)
            session.commit()
        self.save_snapshot(
            state=state,
            playbook_id=playbook_id,
            current_node=current_node,
            next_node=next_node,
            payload_json={"playbook_id": playbook_id},
            run_status=run_status,
        )
        return self.get_case_record(state.case_id)

    def get_case_record(self, case_id: str) -> CaseRecord:
        with self.session_factory() as session:
            record = session.get(CaseRecord, case_id)
            if record is None:
                raise KeyError(case_id)
            return _detach(record)

    def update_case_progress(
        self,
        *,
        state: CaseState,
        playbook_id: str,
        run_status: str,
        current_node: str | None,
        next_node: str | None,
        payload_json: dict[str, Any] | None = None,
        snapshot: bool = True,
    ) -> CaseRecord:
        with self.session_factory() as session:
            record = session.get(CaseRecord, state.case_id)
            if record is None:
                raise KeyError(state.case_id)
            record.playbook_id = playbook_id
            record.applicant_name = state.applicant.full_name
            record.onboarding_status = state.onboarding_status.value
            record.playbook_status = state.playbook_status.value
            record.current_node = current_node
            record.next_node = next_node
            record.run_status = run_status
            record.updated_at = utc_now()
            self._apply_transactions_from_state(session, state)
            if snapshot:
                self._add_snapshot(
                    session,
                    state=state,
                    playbook_id=playbook_id,
                    current_node=current_node,
                    next_node=next_node,
                    payload_json=payload_json or {"playbook_id": playbook_id},
                    run_status=run_status,
                )
            # Single commit keeps case progress, transactions, and the
            # snapshot atomic: a failure leaves the previous node state
            # intact instead of a half-applied step.
            session.commit()
        return self.get_case_record(state.case_id)

    def save_snapshot(
        self,
        *,
        state: CaseState,
        playbook_id: str,
        current_node: str | None,
        next_node: str | None,
        payload_json: dict[str, Any],
        run_status: str,
    ) -> CaseSnapshotRecord:
        with self.session_factory() as session:
            snapshot = self._add_snapshot(
                session,
                state=state,
                playbook_id=playbook_id,
                current_node=current_node,
                next_node=next_node,
                payload_json=payload_json,
                run_status=run_status,
            )
            session.commit()
            return _detach(snapshot)

    def _add_snapshot(
        self,
        session: Session,
        *,
        state: CaseState,
        playbook_id: str,
        current_node: str | None,
        next_node: str | None,
        payload_json: dict[str, Any],
        run_status: str,
    ) -> CaseSnapshotRecord:
        clean_payload = {
            key: value
            for key, value in payload_json.items()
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
        clean_payload["playbook_id"] = playbook_id
        clean_payload["run_status"] = run_status
        snapshot = CaseSnapshotRecord(
            case_id=state.case_id,
            state_json=state.model_dump(mode="json"),
            payload_json=clean_payload,
            current_node=current_node,
            next_node=next_node,
        )
        session.add(snapshot)
        return snapshot

    def latest_snapshot(self, case_id: str) -> CaseSnapshotRecord:
        with self.session_factory() as session:
            snapshot = session.execute(
                select(CaseSnapshotRecord)
                .where(CaseSnapshotRecord.case_id == case_id)
                .order_by(CaseSnapshotRecord.snapshot_id.desc())
                .limit(1)
            ).scalar_one_or_none()
            if snapshot is None:
                raise KeyError(case_id)
            return _detach(snapshot)

    def get_case_state(self, case_id: str) -> CaseState:
        return CaseState.model_validate(self.latest_snapshot(case_id).state_json)

    def list_snapshots(self, case_id: str) -> list[CaseSnapshotRecord]:
        with self.session_factory() as session:
            rows = session.execute(
                select(CaseSnapshotRecord)
                .where(CaseSnapshotRecord.case_id == case_id)
                .order_by(CaseSnapshotRecord.snapshot_id)
            ).scalars()
            return [_detach(row) for row in rows]

    def save_document(
        self,
        *,
        case_id: str,
        document: ParsedDocument,
        source_type: str = "structured_json",
        file_path: str | None = None,
        file_hash: str | None = None,
        original_filename: str | None = None,
    ) -> DocumentRecord:
        with self.session_factory() as session:
            existing = session.get(DocumentRecord, document.document_id)
            if existing is None:
                existing = DocumentRecord(
                    document_id=document.document_id,
                    case_id=case_id,
                    document_type=document.document_type.value,
                    source_type=source_type,
                    parsed_document_json=document.model_dump(mode="json"),
                    original_filename=original_filename,
                    file_path=file_path,
                    file_hash=file_hash,
                )
                session.add(existing)
            else:
                existing.case_id = case_id
                existing.document_type = document.document_type.value
                existing.source_type = source_type
                existing.parsed_document_json = document.model_dump(mode="json")
                existing.original_filename = original_filename
                existing.file_path = file_path
                existing.file_hash = file_hash
            session.commit()
            return _detach(existing)

    def save_documents(
        self,
        *,
        case_id: str,
        documents: list[dict[str, Any]],
    ) -> list[DocumentRecord]:
        with self.session_factory() as session:
            records: list[DocumentRecord] = []
            for item in documents:
                document: ParsedDocument = item["document"]
                existing = session.get(DocumentRecord, document.document_id)
                if existing is None:
                    existing = DocumentRecord(document_id=document.document_id)
                    session.add(existing)
                existing.case_id = case_id
                existing.document_type = document.document_type.value
                existing.source_type = item.get("source_type", "structured_json")
                existing.parsed_document_json = document.model_dump(mode="json")
                existing.original_filename = item.get("original_filename")
                existing.file_path = item.get("file_path")
                existing.file_hash = item.get("file_hash")
                records.append(existing)
            session.commit()
            return [_detach(record) for record in records]

    def list_documents(self, case_id: str) -> list[DocumentRecord]:
        with self.session_factory() as session:
            rows = session.execute(
                select(DocumentRecord)
                .where(DocumentRecord.case_id == case_id)
                .order_by(DocumentRecord.created_at, DocumentRecord.document_id)
            ).scalars()
            return [_detach(row) for row in rows]

    def create_gate(
        self,
        *,
        case_id: str,
        gate_type: str,
        source_node: str,
        resume_node: str,
        source_packet_id: str | None,
        summary: str,
    ) -> HumanGateTaskRecord:
        with self.session_factory() as session:
            pending = self._pending_gate_in_session(session, case_id)
            if pending is not None:
                return _detach(pending)
            gate = HumanGateTaskRecord(
                gate_id=f"gate-{uuid4().hex[:8]}",
                case_id=case_id,
                gate_type=gate_type,
                status="pending",
                source_node=source_node,
                resume_node=resume_node,
                source_packet_id=source_packet_id,
                summary=summary,
            )
            session.add(gate)
            try:
                session.commit()
            except IntegrityError:
                # Another writer created the pending gate between our check
                # and commit; the partial unique index enforces one per case.
                session.rollback()
                pending = self._pending_gate_in_session(session, case_id)
                if pending is None:
                    raise
                return _detach(pending)
            return _detach(gate)

    def get_gate(self, gate_id: str) -> HumanGateTaskRecord:
        with self.session_factory() as session:
            gate = session.get(HumanGateTaskRecord, gate_id)
            if gate is None:
                raise KeyError(gate_id)
            return _detach(gate)

    def pending_gate(self, *, case_id: str) -> HumanGateTaskRecord | None:
        with self.session_factory() as session:
            gate = self._pending_gate_in_session(session, case_id)
            return _detach(gate) if gate is not None else None

    def _pending_gate_in_session(self, session: Session, case_id: str) -> HumanGateTaskRecord | None:
        return session.execute(
            select(HumanGateTaskRecord)
            .where(
                HumanGateTaskRecord.case_id == case_id,
                HumanGateTaskRecord.status == "pending",
            )
            .order_by(HumanGateTaskRecord.created_at.desc())
            .limit(1)
        ).scalar_one_or_none()

    def list_gates(self, case_id: str) -> list[HumanGateTaskRecord]:
        with self.session_factory() as session:
            rows = session.execute(
                select(HumanGateTaskRecord)
                .where(HumanGateTaskRecord.case_id == case_id)
                .order_by(HumanGateTaskRecord.created_at)
            ).scalars()
            return [_detach(row) for row in rows]

    def list_human_gate_tasks(self, *, statuses: set[str] | None = None) -> list[HumanGateTaskRecord]:
        with self.session_factory() as session:
            query = select(HumanGateTaskRecord)
            if statuses is not None:
                query = query.where(HumanGateTaskRecord.status.in_(sorted(statuses)))
            rows = session.execute(
                query.order_by(HumanGateTaskRecord.created_at.desc(), HumanGateTaskRecord.gate_id)
            ).scalars()
            return [_detach(row) for row in rows]

    def resolve_gate(self, *, gate_id: str, decision_payload: dict[str, Any]) -> HumanGateTaskRecord:
        with self.session_factory() as session:
            gate = session.get(HumanGateTaskRecord, gate_id)
            if gate is None:
                raise KeyError(gate_id)
            if gate.status != "pending":
                raise ValueError("gate_already_resolved")
            gate.status = "resolved"
            gate.decision_payload_json = decision_payload
            gate.resolved_at = utc_now()
            session.commit()
            return _detach(gate)

    def reopen_gate(self, *, gate_id: str) -> HumanGateTaskRecord:
        """Reverts a resolved gate to pending after a failed resume run.

        Skips the revert when the workflow already produced a newer pending
        gate, so a case never carries two open gates.
        """
        with self.session_factory() as session:
            gate = session.get(HumanGateTaskRecord, gate_id)
            if gate is None:
                raise KeyError(gate_id)
            if gate.status == "pending":
                return _detach(gate)
            if self._pending_gate_in_session(session, gate.case_id) is not None:
                return _detach(gate)
            gate.status = "pending"
            gate.decision_payload_json = None
            gate.resolved_at = None
            session.commit()
            return _detach(gate)

    def save_audit_event(self, event: AuditEvent) -> AuditEventRecord:
        with self.session_factory() as session:
            record = AuditEventRecord(
                event_id=event.event_id,
                case_id=event.case_id,
                event_type=event.event_type,
                actor_type=event.actor_type,
                message=event.message,
                payload_json=event.payload,
                created_at=event.created_at,
            )
            session.add(record)
            session.commit()
            return _detach(record)

    def list_audit_events(self, case_id: str) -> list[AuditEventRecord]:
        with self.session_factory() as session:
            rows = session.execute(
                select(AuditEventRecord)
                .where(AuditEventRecord.case_id == case_id)
                .order_by(AuditEventRecord.created_at)
            ).scalars()
            return [_detach(row) for row in rows]

    def record_transactions_from_state(self, state: CaseState) -> None:
        with self.session_factory() as session:
            self._apply_transactions_from_state(session, state)
            session.commit()

    def _apply_transactions_from_state(self, session: Session, state: CaseState) -> None:
        for event in state.transaction_events:
            transaction_id = event.transaction_id or event.event_id
            record = session.get(TransactionRecord, transaction_id)
            status = event.sandbox_result.value
            if record is None:
                session.add(
                    TransactionRecord(
                        transaction_id=transaction_id,
                        case_id=state.case_id,
                        event_json=event.model_dump(mode="json"),
                        status=status,
                    )
                )
            else:
                record.event_json = event.model_dump(mode="json")
                record.status = status

    def list_transactions(self, case_id: str) -> list[TransactionRecord]:
        with self.session_factory() as session:
            rows = session.execute(
                select(TransactionRecord)
                .where(TransactionRecord.case_id == case_id)
                .order_by(TransactionRecord.created_at)
            ).scalars()
            return [_detach(row) for row in rows]

    def create_banking_account(
        self,
        *,
        case_id: str,
        account_type: str = "limited",
        status: str = "ACTIVE",
        currency: str = "KRW",
        daily_transfer_limit: int = 3_000_000,
    ) -> BankingAccountRecord:
        with self.session_factory() as session:
            account = BankingAccountRecord(
                account_id=f"limited-{uuid4().hex[:8]}",
                case_id=case_id,
                account_type=account_type,
                status=status,
                balance=0,
                currency=currency,
                daily_transfer_limit=daily_transfer_limit,
            )
            session.add(account)
            session.commit()
            return _detach(account)

    def upgrade_banking_account_to_standard(self, account_id: str) -> BankingAccountRecord:
        with self.session_factory() as session:
            account = session.get(BankingAccountRecord, account_id)
            if account is None:
                raise KeyError(account_id)
            account.account_type = "standard"
            account.updated_at = utc_now()
            session.commit()
            return _detach(account)

    def get_banking_account(self, account_id: str) -> BankingAccountRecord:
        with self.session_factory() as session:
            account = session.get(BankingAccountRecord, account_id)
            if account is None:
                raise KeyError(account_id)
            return _detach(account)

    def create_banking_transaction(
        self,
        *,
        transaction_id: str,
        account_id: str,
        case_id: str,
        transaction_type: str,
        purpose_id: str | None,
        amount: int,
        currency: str,
        counterparty_name: str | None,
        expected_counterparty_name: str | None,
        status: str,
        agent_review_status: str,
        balance_before: int,
        balance_after: int,
        sandbox_result: str,
        sandbox_reason_codes: list[str],
        event_json: dict[str, Any],
        agent_result_json: dict[str, Any],
        update_account_balance: bool,
        gate_packet_id: str | None = None,
    ) -> BankingTransactionRecord:
        with self.session_factory() as session:
            account = session.get(BankingAccountRecord, account_id)
            if account is None:
                raise KeyError(account_id)
            if account.case_id != case_id:
                raise ValueError("banking_account_case_mismatch")
            record = BankingTransactionRecord(
                transaction_id=transaction_id,
                account_id=account_id,
                case_id=case_id,
                transaction_type=transaction_type,
                purpose_id=purpose_id,
                amount=amount,
                currency=currency,
                counterparty_name=counterparty_name,
                expected_counterparty_name=expected_counterparty_name,
                status=status,
                agent_review_status=agent_review_status,
                balance_before=balance_before,
                balance_after=balance_after,
                sandbox_result=sandbox_result,
                sandbox_reason_codes=sandbox_reason_codes,
                gate_packet_id=gate_packet_id,
                event_json=event_json,
                agent_result_json=agent_result_json,
            )
            session.add(record)
            if update_account_balance:
                account.balance = balance_after
                account.updated_at = utc_now()
            session.commit()
            return _detach(record)

    def list_banking_transactions(self, account_id: str) -> list[BankingTransactionRecord]:
        with self.session_factory() as session:
            rows = session.execute(
                select(BankingTransactionRecord)
                .where(BankingTransactionRecord.account_id == account_id)
                .order_by(BankingTransactionRecord.created_at, BankingTransactionRecord.transaction_id)
            ).scalars()
            return [_detach(row) for row in rows]

    def find_banking_transaction_by_gate_packet_id(
        self,
        packet_id: str | None,
    ) -> BankingTransactionRecord | None:
        if packet_id is None:
            return None
        with self.session_factory() as session:
            transaction = session.execute(
                select(BankingTransactionRecord)
                .where(
                    BankingTransactionRecord.status == "PENDING_REVIEW",
                    BankingTransactionRecord.gate_packet_id == packet_id,
                )
                .order_by(BankingTransactionRecord.created_at.desc())
                .limit(1)
            ).scalar_one_or_none()
            if transaction is not None:
                return _detach(transaction)
            # Legacy rows predate the gate_packet_id column; fall back to the
            # packet id embedded in the stored agent result.
            rows = session.execute(
                select(BankingTransactionRecord)
                .where(BankingTransactionRecord.status == "PENDING_REVIEW")
                .order_by(BankingTransactionRecord.created_at.desc())
            ).scalars()
            for row in rows:
                gate = (row.agent_result_json or {}).get("gate", {})
                if gate.get("source_packet_id") == packet_id:
                    return _detach(row)
        return None

    def resolve_banking_pending_transaction(
        self,
        *,
        transaction_id: str,
        approved: bool,
        decision_payload: dict[str, Any],
    ) -> BankingTransactionRecord:
        with self.session_factory() as session:
            transaction = session.get(BankingTransactionRecord, transaction_id)
            if transaction is None:
                raise KeyError(transaction_id)
            if transaction.status != "PENDING_REVIEW":
                raise ValueError("banking_transaction_already_processed")
            account = session.get(BankingAccountRecord, transaction.account_id)
            if account is None:
                raise KeyError(transaction.account_id)

            agent_result = dict(transaction.agent_result_json or {})
            agent_result["officer_decision"] = decision_payload
            is_deposit = transaction.transaction_type == "DEPOSIT"
            transaction.balance_before = account.balance
            if approved:
                if is_deposit:
                    account.balance += transaction.amount
                else:
                    if account.balance < transaction.amount:
                        raise ValueError("insufficient_funds")
                    account.balance -= transaction.amount
                account.updated_at = utc_now()
                transaction.status = "SUCCESS"
                transaction.agent_review_status = "APPROVED_BY_OFFICER"
                transaction.balance_after = account.balance
                transaction.sandbox_result = "SUCCESS"
            else:
                transaction.status = "FAILED"
                transaction.agent_review_status = "REJECTED_BY_OFFICER"
                transaction.balance_after = account.balance
                transaction.sandbox_result = "FAILED"
            transaction.agent_result_json = agent_result
            transaction.updated_at = utc_now()
            session.commit()
            return _detach(transaction)

    def save_policy_document(self, document: PolicyDocument) -> PolicyDocumentRecord:
        with self.session_factory() as session:
            record = session.get(PolicyDocumentRecord, document.policy_id)
            if record is None:
                record = PolicyDocumentRecord(policy_id=document.policy_id)
                session.add(record)
            record.title = document.title
            record.source_type = document.source_type
            record.source_url = document.source_url
            record.source_note = document.source_note
            record.source_path = document.source_path
            record.version = document.version
            record.effective_date = document.effective_date
            record.accessed_at = document.accessed_at
            record.content_hash = document.content_hash
            record.metadata_json = document.metadata
            record.updated_at = utc_now()
            session.commit()
            return _detach(record)

    def get_policy_document(self, policy_id: str) -> PolicyDocumentRecord:
        with self.session_factory() as session:
            record = session.get(PolicyDocumentRecord, policy_id)
            if record is None:
                raise KeyError(policy_id)
            return _detach(record)

    def list_policy_documents(self) -> list[PolicyDocumentRecord]:
        with self.session_factory() as session:
            rows = session.execute(
                select(PolicyDocumentRecord).order_by(PolicyDocumentRecord.policy_id)
            ).scalars()
            return [_detach(row) for row in rows]

    def replace_policy_chunks(self, *, policy_id: str, chunks: list[dict[str, Any]]) -> list[PolicyChunkRecord]:
        with self.session_factory() as session:
            existing = session.execute(
                select(PolicyChunkRecord).where(PolicyChunkRecord.policy_id == policy_id)
            ).scalars()
            for chunk in existing:
                session.delete(chunk)
            records: list[PolicyChunkRecord] = []
            for chunk in chunks:
                record = PolicyChunkRecord(
                    chunk_id=chunk["chunk_id"],
                    policy_id=policy_id,
                    section=chunk["section"],
                    text=chunk["text"],
                    embedding_json=chunk.get("embedding_json", []),
                    token_count=chunk.get("token_count", 0),
                    metadata_json=chunk.get("metadata_json", {}),
                )
                session.add(record)
                records.append(record)
            session.commit()
            return [_detach(record) for record in records]

    def list_policy_chunks(self, policy_id: str | None = None) -> list[PolicyChunkRecord]:
        with self.session_factory() as session:
            statement = select(PolicyChunkRecord)
            if policy_id is not None:
                statement = statement.where(PolicyChunkRecord.policy_id == policy_id)
            rows = session.execute(
                statement.order_by(PolicyChunkRecord.policy_id, PolicyChunkRecord.section)
            ).scalars()
            return [_detach(row) for row in rows]

    def save_policy_retrieval_log(self, result: PolicyRetrievalResult) -> PolicyRetrievalLogRecord:
        with self.session_factory() as session:
            record = PolicyRetrievalLogRecord(
                retrieval_id=result.retrieval_id,
                case_id=result.case_id,
                query=result.query,
                top_k=result.top_k,
                score_threshold=result.score_threshold,
                retrieved_chunks_json=[
                    ref.model_dump(mode="json") for ref in result.retrieved_policy_refs
                ],
                embedding_model=result.embedding_model,
            )
            session.add(record)
            session.commit()
            return _detach(record)

    def list_policy_retrieval_logs(self, case_id: str) -> list[PolicyRetrievalLogRecord]:
        with self.session_factory() as session:
            rows = session.execute(
                select(PolicyRetrievalLogRecord)
                .where(PolicyRetrievalLogRecord.case_id == case_id)
                .order_by(PolicyRetrievalLogRecord.created_at)
            ).scalars()
            return [_detach(row) for row in rows]

    def save_policy_assessment(self, assessment: PolicyGroundedAssessment) -> PolicyAssessmentRecord:
        with self.session_factory() as session:
            record = PolicyAssessmentRecord(
                assessment_id=assessment.assessment_id,
                case_id=assessment.case_id,
                playbook_id=assessment.playbook_id,
                related_finding_ids_json=assessment.related_finding_ids,
                retrieved_policy_refs_json=[
                    ref.model_dump(mode="json") for ref in assessment.retrieved_policy_refs
                ],
                summary=assessment.summary,
                officer_checkpoints_json=assessment.officer_checkpoints,
                limitations_json=assessment.limitations,
                assessment_json=assessment.model_dump(mode="json"),
            )
            session.add(record)
            session.commit()
            return _detach(record)

    def list_policy_assessments(self, case_id: str) -> list[PolicyAssessmentRecord]:
        with self.session_factory() as session:
            rows = session.execute(
                select(PolicyAssessmentRecord)
                .where(PolicyAssessmentRecord.case_id == case_id)
                .order_by(PolicyAssessmentRecord.created_at)
            ).scalars()
            return [_detach(row) for row in rows]


class SqliteAuditLogger:
    def __init__(self, repository: ArcBridgeRepository):
        self.repository = repository

    def log(
        self,
        *,
        case_id: str,
        event_type: str,
        actor_type: str,
        message: str,
        payload: dict | BaseModel | None = None,
    ) -> AuditEvent:
        payload_data = payload.model_dump(mode="json") if isinstance(payload, BaseModel) else payload or {}
        event = AuditEvent(
            event_id=str(uuid4()),
            case_id=case_id,
            event_type=event_type,
            actor_type=actor_type,
            message=message,
            payload=payload_data,
        )
        self.repository.save_audit_event(event)
        return event


def record_to_dict(record: Any) -> dict[str, Any]:
    data: dict[str, Any] = {}
    for key, value in record.__dict__.items():
        if key.startswith("_"):
            continue
        data[key] = _json_value(value)
    return data


def _json_value(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    return value


def _detach(record: Any) -> Any:
    return record
