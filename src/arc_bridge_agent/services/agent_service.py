from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any
from uuid import uuid4

from arc_bridge_agent.config import AppConfig, MissingConfigurationError
from arc_bridge_agent.parsers import LlamaParseDocumentParser
from arc_bridge_agent.persistence.repositories import ArcBridgeRepository, record_to_dict
from arc_bridge_agent.playbooks import load_playbook
from arc_bridge_agent.sample_cases import sample_applicant, sample_documents
from arc_bridge_agent.schemas import (
    ApplicantSummary,
    CaseState,
    ConversionDecisionRecord,
    ExceptionDecision,
    ExceptionReviewDecision,
    OfficerDecisionRecord,
    OnboardingStatus,
    ParsedDocument,
    DocumentType,
)
from arc_bridge_agent.services.case_locks import CaseLockRegistry
from arc_bridge_agent.services.file_storage import LocalFileStorage
from arc_bridge_agent.services.file_storage import StoredFile
from arc_bridge_agent.services.realtime import (
    RealtimePublisher,
    publish_banking_updated,
    publish_officer_task_resolved,
)
from arc_bridge_agent.services.workflow_runner import WorkflowRunner


class ConflictError(Exception):
    pass


class DocumentParsingError(Exception):
    pass


# Audit identity for gate decisions. Assigned server-side so the client
# cannot forge who made a decision; replace with the authenticated officer
# identity once the console gains real authentication.
SERVER_DECISION_ACTOR = "officer-api"


class ParserResultError(Exception):
    pass


class ServiceConfigurationError(Exception):
    pass


@dataclass(frozen=True)
class UploadedDocumentInput:
    filename: str
    content: bytes
    document_type: str


@dataclass(frozen=True)
class UploadedDocumentPlan:
    filename: str
    content: bytes
    document_type: DocumentType
    document_id: str


@dataclass(frozen=True)
class UploadedDocumentCommit:
    document: ParsedDocument
    stored_file: StoredFile
    original_filename: str


@dataclass(frozen=True)
class DocumentDownload:
    path: Path
    filename: str


class AgentService:
    def __init__(
        self,
        *,
        repository: ArcBridgeRepository,
        reasoning_client: Any | None = None,
        config: AppConfig | None = None,
        document_parser: Any | None = None,
        file_storage: LocalFileStorage | None = None,
        realtime_event_broker: RealtimePublisher | None = None,
        case_locks: CaseLockRegistry | None = None,
    ):
        self.repository = repository
        self.reasoning_client = reasoning_client
        self.config = config
        self.document_parser = document_parser
        self.file_storage = file_storage or LocalFileStorage()
        self.realtime_event_broker = realtime_event_broker
        self.case_locks = case_locks or CaseLockRegistry()

    def create_case(self, *, playbook_id: str, applicant: ApplicantSummary) -> dict[str, Any]:
        load_playbook(playbook_id)
        state = CaseState(
            case_id=f"case-{playbook_id}-{uuid4().hex[:8]}",
            applicant=applicant,
        )
        self.repository.create_case(
            state=state,
            playbook_id=playbook_id,
            current_node=None,
            next_node="initialize_case",
        )
        return self.case_summary(state.case_id)

    def create_demo_case(self, *, playbook_id: str) -> dict[str, Any]:
        state = CaseState(
            case_id=f"case-{playbook_id}-{uuid4().hex[:8]}",
            applicant=sample_applicant(playbook_id),
            documents=sample_documents(playbook_id),
        )
        self.repository.create_case(
            state=state,
            playbook_id=playbook_id,
            current_node=None,
            next_node="initialize_case",
        )
        for document in state.documents:
            self.repository.save_document(case_id=state.case_id, document=document)
        return self.case_summary(state.case_id)

    def add_document(
        self,
        *,
        case_id: str,
        document: ParsedDocument,
        source_type: str = "structured_json",
        file_path: str | None = None,
        file_hash: str | None = None,
        original_filename: str | None = None,
    ) -> dict[str, Any]:
        record = self.repository.get_case_record(case_id)
        state = self.repository.get_case_state(case_id)
        state.documents = [
            existing for existing in state.documents if existing.document_id != document.document_id
        ]
        state.documents.append(document)
        state.onboarding_status = OnboardingStatus.DOCUMENTS_UPLOADED
        self.repository.save_document(
            case_id=case_id,
            document=document,
            source_type=source_type,
            file_path=file_path,
            file_hash=file_hash,
            original_filename=original_filename,
        )
        self.repository.update_case_progress(
            state=state,
            playbook_id=record.playbook_id,
            run_status=record.run_status,
            current_node=record.current_node,
            next_node=record.next_node,
            payload_json={"playbook_id": record.playbook_id},
        )
        return {
            "case_id": case_id,
            "document_id": document.document_id,
            "document_type": document.document_type.value,
            "source_type": source_type,
            "filename": original_filename,
            "file_hash": file_hash,
            "parsed_document": document.model_dump(mode="json"),
        }

    def upload_document_file(
        self,
        *,
        case_id: str,
        filename: str,
        content: bytes,
        document_type: str,
    ) -> dict[str, Any]:
        batch_response = self.upload_document_files(
            case_id=case_id,
            files=[
                UploadedDocumentInput(
                    filename=filename,
                    content=content,
                    document_type=document_type,
                )
            ],
        )
        return batch_response["documents"][0]

    def upload_document_files(
        self,
        *,
        case_id: str,
        files: list[UploadedDocumentInput | dict[str, Any]],
    ) -> dict[str, Any]:
        self.repository.get_case_record(case_id)
        plans = self._plan_batch_upload(files)

        try:
            parser = self._document_parser()
        except MissingConfigurationError as exc:
            raise ServiceConfigurationError(str(exc)) from exc

        stored_files: list[StoredFile] = []
        commits: list[UploadedDocumentCommit] = []
        try:
            for plan in plans:
                stored_files.append(
                    self.file_storage.save_upload(
                        case_id=case_id,
                        document_id=plan.document_id,
                        filename=plan.filename,
                        content=plan.content,
                    )
                )

            for plan, stored_file in zip(plans, stored_files, strict=True):
                try:
                    parsed = parser.parse_document(stored_file.path, plan.document_type)
                except Exception as exc:
                    raise DocumentParsingError(str(exc)) from exc

                try:
                    parsed_document = ParsedDocument.model_validate(parsed)
                except Exception as exc:
                    raise ParserResultError("parser_result_schema_invalid") from exc

                commits.append(
                    UploadedDocumentCommit(
                        document=self._normalize_parsed_document(
                            parsed_document,
                            document_id=plan.document_id,
                            document_type=plan.document_type,
                        ),
                        stored_file=stored_file,
                        original_filename=(
                            stored_file.original_filename
                            or f"{plan.document_type.value}{stored_file.extension}"
                        ),
                    )
                )
        except (DocumentParsingError, ParserResultError):
            self._cleanup_stored_files(stored_files)
            raise
        except Exception:
            self._cleanup_stored_files(stored_files)
            raise

        return self.add_documents_batch(case_id=case_id, documents=commits)

    def add_documents_batch(
        self,
        *,
        case_id: str,
        documents: list[UploadedDocumentCommit],
    ) -> dict[str, Any]:
        if not documents:
            raise ValueError("files_required")

        record = self.repository.get_case_record(case_id)
        state = self.repository.get_case_state(case_id)
        incoming_ids = {item.document.document_id for item in documents}
        state.documents = [
            existing for existing in state.documents if existing.document_id not in incoming_ids
        ]
        state.documents.extend(item.document for item in documents)
        state.onboarding_status = OnboardingStatus.DOCUMENTS_UPLOADED
        self.repository.save_documents(
            case_id=case_id,
            documents=[
                {
                    "document": item.document,
                    "source_type": "uploaded_file",
                    "original_filename": item.original_filename,
                    "file_path": item.stored_file.path.as_posix(),
                    "file_hash": item.stored_file.file_hash,
                }
                for item in documents
            ],
        )
        self.repository.update_case_progress(
            state=state,
            playbook_id=record.playbook_id,
            run_status=record.run_status,
            current_node=record.current_node,
            next_node=record.next_node,
            payload_json={"playbook_id": record.playbook_id},
        )
        return {
            "case_id": case_id,
            "documents": [
                self._document_response(
                    case_id=case_id,
                    document=item.document,
                    source_type="uploaded_file",
                    original_filename=item.original_filename,
                    file_hash=item.stored_file.file_hash,
                )
                for item in documents
            ],
        }

    def list_documents(self, *, case_id: str) -> list[dict[str, Any]]:
        self.repository.get_case_record(case_id)
        documents = []
        for record in self.repository.list_documents(case_id):
            documents.append(
                {
                    "document_id": record.document_id,
                    "case_id": record.case_id,
                    "document_type": record.document_type,
                    "source_type": record.source_type,
                    "filename": record.original_filename,
                    "file_hash": record.file_hash,
                    "parsed_document": record.parsed_document_json,
                    "created_at": record.created_at.isoformat(),
                }
            )
        return documents

    def download_document(self, *, case_id: str, document_id: str) -> DocumentDownload:
        self.repository.get_case_record(case_id)
        for record in self.repository.list_documents(case_id):
            if record.document_id != document_id:
                continue
            if not record.file_path:
                raise KeyError(document_id)
            try:
                path = self.file_storage.download_path(record.file_path)
            except FileNotFoundError as exc:
                raise KeyError(document_id) from exc
            return DocumentDownload(
                path=path,
                filename=record.original_filename or f"{record.document_type}{path.suffix.lower()}",
            )
        raise KeyError(document_id)

    def run_case(self, *, case_id: str) -> dict[str, Any]:
        with self.case_locks.hold(case_id):
            record = self.repository.get_case_record(case_id)
            gate = self.repository.pending_gate(case_id=case_id)
            # A pending gate blocks the run even when run_status is "failed"
            # (a reopened gate after a failed resume); resolving the gate is
            # the only way forward, otherwise the workflow would restart and
            # replay nodes that already committed.
            if record.run_status == "waiting_human" or gate is not None:
                state = self.repository.get_case_state(case_id)
                return {
                    "case_id": case_id,
                    "playbook_id": record.playbook_id,
                    "run_status": record.run_status,
                    "onboarding_status": state.onboarding_status.value,
                    "current_node": record.current_node,
                    "next_node": record.next_node,
                    "gate": record_to_dict(gate) if gate else None,
                }
            state = self.repository.get_case_state(case_id)
            if not state.documents:
                raise ConflictError("structured_document_required")
            runner = self._runner()
            start_node = record.next_node or "initialize_case"
            result = runner.run_until_gate_or_done(
                case_id=case_id,
                playbook_id=record.playbook_id,
                start_node=start_node,
            )
            return result.model_dump()

    def resolve_gate(
        self,
        *,
        case_id: str,
        gate_id: str,
        decision_payload: dict[str, Any],
        mode: str = "auto",
    ) -> dict[str, Any]:
        if mode not in {"auto", "interactive"}:
            raise ValueError("unsupported_decision_mode")
        with self.case_locks.hold(case_id):
            gate = self.repository.get_gate(gate_id)
            if gate.case_id != case_id:
                raise KeyError(gate_id)
            record = self.repository.get_case_record(case_id)
            state = self.repository.get_case_state(case_id)
            normalized_decision, payload_key = self._decision_for_gate(
                gate_type=gate.gate_type,
                raw_payload=decision_payload,
                state=state,
                source_packet_id=gate.source_packet_id,
            )
            resolved_gate = self.repository.resolve_gate(
                gate_id=gate_id,
                decision_payload=normalized_decision,
            )
            # A failed resume records the failed node as both current_node
            # and next_node; a retry of the reopened gate restarts there so
            # nodes that already committed side effects are not replayed.
            start_node = resolved_gate.resume_node
            if (
                record.run_status == "failed"
                and record.next_node is not None
                and record.next_node == record.current_node
            ):
                start_node = record.next_node
            runner = self._runner()
            try:
                result = runner.run_until_gate_or_done(
                    case_id=case_id,
                    playbook_id=record.playbook_id,
                    start_node=start_node,
                    decision_payload_key=payload_key,
                    decision_payload=normalized_decision,
                    stop_before_nodes=self._interactive_stop_before_nodes(gate.gate_type, mode),
                )
                self._resolve_banking_transaction_for_gate(
                    gate_type=gate.gate_type,
                    source_packet_id=gate.source_packet_id,
                    normalized_decision=normalized_decision,
                )
            except Exception:
                # The resume run failed after the gate was already marked
                # resolved; reopen it so the officer can retry the decision
                # instead of leaving the case stuck without an open gate.
                self.repository.reopen_gate(gate_id=gate_id)
                raise
            publish_officer_task_resolved(
                self.realtime_event_broker,
                case_id=case_id,
                gate_id=resolved_gate.gate_id,
                gate_type=resolved_gate.gate_type,
            )
            return result.model_dump()

    def get_case_detail(self, *, case_id: str) -> dict[str, Any]:
        record = self.repository.get_case_record(case_id)
        state = self.repository.get_case_state(case_id)
        return {
            "case_id": case_id,
            "playbook_id": record.playbook_id,
            "run_status": record.run_status,
            "onboarding_status": state.onboarding_status.value,
            "current_node": record.current_node,
            "next_node": record.next_node,
            "state": state.model_dump(mode="json"),
        }

    def case_summary(self, case_id: str) -> dict[str, Any]:
        record = self.repository.get_case_record(case_id)
        return {
            "case_id": case_id,
            "playbook_id": record.playbook_id,
            "run_status": record.run_status,
            "onboarding_status": record.onboarding_status,
            "playbook_status": record.playbook_status,
            "current_node": record.current_node,
            "next_node": record.next_node,
        }

    def list_gates(self, *, case_id: str) -> list[dict[str, Any]]:
        self.repository.get_case_record(case_id)
        return [record_to_dict(gate) for gate in self.repository.list_gates(case_id)]

    def list_officer_tasks(self, *, status: str = "pending") -> dict[str, Any]:
        gates = self.repository.list_human_gate_tasks(
            statuses=self._officer_storage_statuses(status)
        )
        return {"tasks": [self._officer_task_from_gate(gate) for gate in gates]}

    def list_audit_events(self, *, case_id: str) -> list[dict[str, Any]]:
        self.repository.get_case_record(case_id)
        return [record_to_dict(event) for event in self.repository.list_audit_events(case_id)]

    def list_snapshots(self, *, case_id: str) -> list[dict[str, Any]]:
        self.repository.get_case_record(case_id)
        return [
            {
                "snapshot_id": snapshot.snapshot_id,
                "case_id": snapshot.case_id,
                "state": snapshot.state_json,
                "payload": snapshot.payload_json,
                "current_node": snapshot.current_node,
                "next_node": snapshot.next_node,
                "created_at": snapshot.created_at.isoformat(),
            }
            for snapshot in self.repository.list_snapshots(case_id)
        ]

    def _officer_storage_statuses(self, status: str) -> set[str] | None:
        if status == "pending":
            return {"pending"}
        if status == "completed":
            return {"resolved"}
        if status == "all":
            return {"pending", "resolved"}
        raise ValueError("unsupported_officer_task_status")

    def _officer_task_from_gate(self, gate: Any) -> dict[str, Any]:
        case_record = self.repository.get_case_record(gate.case_id)
        copy = self._officer_task_copy(gate.gate_type)
        details = self._officer_task_details(gate)
        if details is None:
            details = {
                "summary": gate.summary or copy["summary"],
                "review_reasons": copy["review_reasons"],
                "risk_signals": [],
            }
        return {
            "case_id": gate.case_id,
            "gate_id": gate.gate_id,
            "gate_type": gate.gate_type,
            "status": "completed" if gate.status == "resolved" else "pending",
            "title": copy["title"],
            "customer_name": case_record.applicant_name,
            "business_id": self._officer_business_id(gate),
            "received_at": gate.created_at.isoformat(),
            "priority": copy["priority"],
            "summary": details["summary"],
            "review_reasons": details["review_reasons"],
            "risk_signals": details["risk_signals"],
        }

    def _officer_task_details(self, gate: Any) -> dict[str, Any] | None:
        """Builds the task body from the review packet the gate points at.

        Returns None when the case state has no packet for this gate; the
        caller then falls back to generic copy instead of fabricating
        transaction details that never happened.
        """
        try:
            state = self.repository.get_case_state(gate.case_id)
        except KeyError:
            return None
        if gate.gate_type == "onboarding_officer_decision":
            packet = state.review_packet
            if packet is None:
                return None
            return {
                "summary": gate.summary or packet.summary,
                "review_reasons": (
                    [finding.message for finding in packet.findings]
                    or list(packet.officer_checkpoints)
                ),
                "risk_signals": sorted({finding.finding_type for finding in packet.findings}),
            }
        if gate.gate_type == "transaction_exception_review":
            packet = next(
                (
                    candidate
                    for candidate in state.exception_review_packets
                    if candidate.packet_id == gate.source_packet_id
                ),
                state.exception_review_packets[-1] if state.exception_review_packets else None,
            )
            if packet is None:
                return None
            return {
                "summary": gate.summary or packet.summary,
                "review_reasons": (
                    [finding.message for finding in packet.findings]
                    or list(packet.recommended_actions)
                ),
                "risk_signals": sorted({finding.finding_type for finding in packet.findings}),
            }
        if gate.gate_type == "arc_conversion_decision":
            packet = state.conversion_packet
            if packet is None:
                return None
            return {
                "summary": gate.summary or packet.comparison_result,
                "review_reasons": list(packet.officer_checkpoints),
                "risk_signals": [],
            }
        return None

    def _officer_business_id(self, gate: Any) -> str:
        suffix = gate.gate_id.rsplit("-", 1)[-1].upper()
        if gate.gate_type == "transaction_exception_review":
            return f"TX-{suffix}"
        if gate.gate_type == "arc_conversion_decision":
            return f"ARC-{suffix}"
        return f"ONB-{suffix}"

    def _officer_task_copy(self, gate_type: str) -> dict[str, Any]:
        # Title/priority are UI labels; summary/review_reasons are generic
        # fallbacks used only when the case state carries no packet for the
        # gate. They must never fabricate concrete amounts or names.
        copies: dict[str, dict[str, Any]] = {
            "onboarding_officer_decision": {
                "title": "온보딩 심사",
                "priority": "review",
                "summary": (
                    "제출 서류에 대한 자동 검증이 완료되었습니다. "
                    "제한계좌 발급 전 담당자 확인이 필요합니다."
                ),
                "review_reasons": ["심사 패킷의 판정 근거를 확인해 주세요."],
            },
            "transaction_exception_review": {
                "title": "송금 사전심사",
                "priority": "high",
                "summary": (
                    "거래 예외가 감지되어 실행 전 담당자 검토가 필요합니다. "
                    "검토가 끝날 때까지 거래는 보류 상태로 유지됩니다."
                ),
                "review_reasons": ["심사 패킷의 거래 예외 근거를 확인해 주세요."],
            },
            "arc_conversion_decision": {
                "title": "일반계좌 전환 심사",
                "priority": "review",
                "summary": (
                    "일반계좌 전환 후보가 생성되었습니다. "
                    "ARC 정보와 기존 고객정보 확인 후 전환을 결정해 주세요."
                ),
                "review_reasons": ["ARC 정보와 기존 고객정보의 동일성을 확인해 주세요."],
            },
        }
        return copies.get(
            gate_type,
            {
                "title": "담당자 검토",
                "priority": "review",
                "summary": "담당자 확인이 필요한 업무입니다.",
                "review_reasons": ["담당자 확인 필요"],
            },
        )

    def _runner(self) -> WorkflowRunner:
        return WorkflowRunner(
            repository=self.repository,
            reasoning_client=self.reasoning_client,
            config=self.config,
            realtime_event_broker=self.realtime_event_broker,
        )

    def _document_parser(self) -> Any:
        if self.document_parser is not None:
            return self.document_parser
        config = self.config or AppConfig.from_env()
        return LlamaParseDocumentParser(config)

    def _plan_batch_upload(
        self,
        files: list[UploadedDocumentInput | dict[str, Any]],
    ) -> list[UploadedDocumentPlan]:
        if not files:
            raise ValueError("files_required")

        plans: list[UploadedDocumentPlan] = []
        seen_document_types: set[DocumentType] = set()
        for item in files:
            upload_input = self._upload_input(item)
            document_type = DocumentType(upload_input.document_type)
            if document_type in seen_document_types:
                raise ValueError("duplicate_document_type_in_batch")
            seen_document_types.add(document_type)
            self.file_storage.validate_upload(
                filename=upload_input.filename,
                content=upload_input.content,
            )
            plans.append(
                UploadedDocumentPlan(
                    filename=upload_input.filename,
                    content=upload_input.content,
                    document_type=document_type,
                    document_id=f"doc-{document_type.value.replace('_', '-')}-{uuid4().hex[:8]}",
                )
            )
        return plans

    def _upload_input(self, item: UploadedDocumentInput | dict[str, Any]) -> UploadedDocumentInput:
        if isinstance(item, UploadedDocumentInput):
            return item
        return UploadedDocumentInput(
            filename=item["filename"],
            content=item["content"],
            document_type=item["document_type"],
        )

    def _cleanup_stored_files(self, stored_files: list[StoredFile]) -> None:
        for stored_file in stored_files:
            self.file_storage.cleanup_upload(stored_file.path)

    def _document_response(
        self,
        *,
        case_id: str,
        document: ParsedDocument,
        source_type: str,
        original_filename: str | None,
        file_hash: str | None,
    ) -> dict[str, Any]:
        return {
            "case_id": case_id,
            "document_id": document.document_id,
            "document_type": document.document_type.value,
            "source_type": source_type,
            "filename": original_filename,
            "file_hash": file_hash,
            "parsed_document": document.model_dump(mode="json"),
        }

    def _normalize_parsed_document(
        self,
        document: ParsedDocument,
        *,
        document_id: str,
        document_type: DocumentType,
    ) -> ParsedDocument:
        return document.model_copy(
            update={
                "document_id": document_id,
                "document_type": document_type,
                "fields": [
                    field.model_copy(
                        update={
                            "document_id": document_id,
                            "document_type": document_type,
                        }
                    )
                    for field in document.fields
                ],
            }
        )

    def _decision_for_gate(
        self,
        *,
        gate_type: str,
        raw_payload: dict[str, Any],
        state: CaseState,
        source_packet_id: str | None,
    ) -> tuple[dict[str, Any], str]:
        if gate_type == "onboarding_officer_decision":
            decision = OfficerDecisionRecord.model_validate(
                {
                    "decision_type": raw_payload.get("decision_type"),
                    "decision_reason": raw_payload.get("decision_reason", ""),
                    "reviewed_findings": raw_payload.get("reviewed_findings", []),
                    "override_reason": raw_payload.get("override_reason"),
                    "decided_by": SERVER_DECISION_ACTOR,
                }
            )
            return decision.model_dump(mode="json"), "pending_officer_decision"

        if gate_type == "transaction_exception_review":
            packet = next(
                (
                    packet
                    for packet in state.exception_review_packets
                    if packet.packet_id == source_packet_id
                ),
                state.exception_review_packets[-1] if state.exception_review_packets else None,
            )
            if packet is None:
                raise ValueError("exception_review_packet_missing")
            decision = ExceptionReviewDecision.model_validate(
                {
                    "decision_id": f"exception-decision-{uuid4().hex[:8]}",
                    "case_id": state.case_id,
                    "event_id": packet.event_id,
                    "decision": raw_payload.get("decision"),
                    "officer_notes": raw_payload.get("officer_notes", ""),
                    "required_followups": raw_payload.get("required_followups", []),
                    "decided_by": SERVER_DECISION_ACTOR,
                }
            )
            return decision.model_dump(mode="json"), "pending_exception_decision"

        if gate_type == "arc_conversion_decision":
            decision = ConversionDecisionRecord.model_validate(
                {
                    "decision_id": f"conversion-decision-{uuid4().hex[:8]}",
                    "case_id": state.case_id,
                    "decision": raw_payload.get("decision"),
                    "decision_reason": raw_payload.get("decision_reason", ""),
                    "decided_by": SERVER_DECISION_ACTOR,
                }
            )
            return decision.model_dump(mode="json"), "pending_conversion_decision"

        raise ValueError(f"Unsupported gate type: {gate_type}")

    def _interactive_stop_before_nodes(self, gate_type: str, mode: str) -> set[str]:
        if mode != "interactive":
            return set()
        if gate_type == "onboarding_officer_decision":
            # A supplement request must pause before the demo auto-fills
            # supplement documents, so the customer actually uploads them.
            return {"create_settlement_plan", "receive_supplement_documents"}
        if gate_type == "transaction_exception_review":
            return {"receive_arc_document"}
        return set()

    def _resolve_banking_transaction_for_gate(
        self,
        *,
        gate_type: str,
        source_packet_id: str | None,
        normalized_decision: dict[str, Any],
    ) -> None:
        if gate_type != "transaction_exception_review":
            return
        transaction = self.repository.find_banking_transaction_by_gate_packet_id(source_packet_id)
        if transaction is None:
            return
        decision = ExceptionReviewDecision.model_validate(normalized_decision)
        if decision.decision == ExceptionDecision.APPROVE_EXCEPTION:
            updated_transaction = self.repository.resolve_banking_pending_transaction(
                transaction_id=transaction.transaction_id,
                approved=True,
                decision_payload=normalized_decision,
            )
            publish_banking_updated(
                self.realtime_event_broker,
                case_id=updated_transaction.case_id,
                account_id=updated_transaction.account_id,
                transaction_id=updated_transaction.transaction_id,
                reason="pending_transaction_resolved",
            )
        elif decision.decision == ExceptionDecision.REJECT_TRANSACTION:
            updated_transaction = self.repository.resolve_banking_pending_transaction(
                transaction_id=transaction.transaction_id,
                approved=False,
                decision_payload=normalized_decision,
            )
            publish_banking_updated(
                self.realtime_event_broker,
                case_id=updated_transaction.case_id,
                account_id=updated_transaction.account_id,
                transaction_id=updated_transaction.transaction_id,
                reason="pending_transaction_resolved",
            )
