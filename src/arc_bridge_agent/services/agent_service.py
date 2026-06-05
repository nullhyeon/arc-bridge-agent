from __future__ import annotations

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
    ExceptionReviewDecision,
    OfficerDecisionRecord,
    OnboardingStatus,
    ParsedDocument,
    DocumentType,
)
from arc_bridge_agent.services.file_storage import LocalFileStorage
from arc_bridge_agent.services.workflow_runner import WorkflowRunner


class ConflictError(Exception):
    pass


class DocumentParsingError(Exception):
    pass


class ParserResultError(Exception):
    pass


class ServiceConfigurationError(Exception):
    pass


class AgentService:
    def __init__(
        self,
        *,
        repository: ArcBridgeRepository,
        reasoning_client: Any | None = None,
        config: AppConfig | None = None,
        document_parser: Any | None = None,
        file_storage: LocalFileStorage | None = None,
    ):
        self.repository = repository
        self.reasoning_client = reasoning_client
        self.config = config
        self.document_parser = document_parser
        self.file_storage = file_storage or LocalFileStorage()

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
            "file_path": file_path,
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
        self.repository.get_case_record(case_id)
        normalized_type = DocumentType(document_type)
        document_id = f"doc-{normalized_type.value.replace('_', '-')}-{uuid4().hex[:8]}"
        stored = self.file_storage.save_upload(
            case_id=case_id,
            document_id=document_id,
            filename=filename,
            content=content,
        )

        try:
            parser = self._document_parser()
        except MissingConfigurationError as exc:
            raise ServiceConfigurationError(str(exc)) from exc

        try:
            parsed = parser.parse_document(stored.path, normalized_type)
        except Exception as exc:
            raise DocumentParsingError(str(exc)) from exc

        try:
            parsed_document = ParsedDocument.model_validate(parsed)
        except Exception as exc:
            raise ParserResultError("parser_result_schema_invalid") from exc

        normalized_document = self._normalize_parsed_document(
            parsed_document,
            document_id=document_id,
            document_type=normalized_type,
        )
        return self.add_document(
            case_id=case_id,
            document=normalized_document,
            source_type="uploaded_file",
            file_path=stored.path.as_posix(),
            file_hash=stored.file_hash,
        )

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
                    "file_path": record.file_path,
                    "file_hash": record.file_hash,
                    "parsed_document": record.parsed_document_json,
                    "created_at": record.created_at.isoformat(),
                }
            )
        return documents

    def run_case(self, *, case_id: str) -> dict[str, Any]:
        record = self.repository.get_case_record(case_id)
        if record.run_status == "waiting_human":
            gate = self.repository.pending_gate(case_id=case_id)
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

    def resolve_gate(self, *, case_id: str, gate_id: str, decision_payload: dict[str, Any]) -> dict[str, Any]:
        gate = self.repository.get_gate(gate_id)
        if gate.case_id != case_id:
            raise KeyError(gate_id)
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
        runner = self._runner()
        result = runner.run_until_gate_or_done(
            case_id=case_id,
            playbook_id=self.repository.get_case_record(case_id).playbook_id,
            start_node=resolved_gate.resume_node,
            decision_payload_key=payload_key,
            decision_payload=normalized_decision,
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

    def _runner(self) -> WorkflowRunner:
        return WorkflowRunner(
            repository=self.repository,
            reasoning_client=self.reasoning_client,
            config=self.config,
        )

    def _document_parser(self) -> Any:
        if self.document_parser is not None:
            return self.document_parser
        config = self.config or AppConfig.from_env()
        return LlamaParseDocumentParser(config)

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
                    "decided_by": raw_payload.get("decided_by", "officer-api"),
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
                    "decided_by": raw_payload.get("decided_by", "officer-api"),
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
                    "decided_by": raw_payload.get("decided_by", "officer-api"),
                }
            )
            return decision.model_dump(mode="json"), "pending_conversion_decision"

        raise ValueError(f"Unsupported gate type: {gate_type}")
