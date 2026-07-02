from __future__ import annotations

from typing import Literal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from arc_bridge_agent.schemas import ApplicantSummary, DocumentType, ParsedDocument


class CaseCreateRequest(BaseModel):
    playbook_id: str
    applicant: ApplicantSummary


class GateDecisionRequest(BaseModel):
    """Officer decision payload; `decided_by` is assigned server-side."""

    model_config = ConfigDict(extra="forbid")

    decision_type: str | None = None
    decision: str | None = None
    decision_reason: str = ""
    reviewed_findings: list[str] = Field(default_factory=list)
    override_reason: str | None = None
    officer_notes: str = ""
    required_followups: list[str] = Field(default_factory=list)


class DocumentCreateRequest(BaseModel):
    document: ParsedDocument


class CaseSummaryResponse(BaseModel):
    case_id: str
    playbook_id: str
    run_status: str
    onboarding_status: str
    playbook_status: str | None = None
    current_node: str | None = None
    next_node: str | None = None


class CaseDetailResponse(CaseSummaryResponse):
    state: dict[str, Any]


class DocumentCreateResponse(BaseModel):
    case_id: str
    document_id: str
    document_type: str
    source_type: str


class GateResponse(BaseModel):
    gate_id: str
    case_id: str
    gate_type: str
    status: str
    source_node: str
    resume_node: str
    source_packet_id: str | None = None
    summary: str = ""
    decision_payload_json: dict[str, Any] | None = None
    created_at: str
    resolved_at: str | None = None


class OfficerTaskItem(BaseModel):
    case_id: str
    gate_id: str
    gate_type: str
    status: Literal["pending", "completed"]
    title: str
    customer_name: str
    business_id: str
    received_at: str
    priority: str
    summary: str
    review_reasons: list[str] = Field(default_factory=list)
    risk_signals: list[str] = Field(default_factory=list)


class OfficerTasksResponse(BaseModel):
    tasks: list[OfficerTaskItem] = Field(default_factory=list)


class WorkflowRunResponse(BaseModel):
    case_id: str
    playbook_id: str
    run_status: str
    onboarding_status: str
    current_node: str | None = None
    next_node: str | None = None
    gate: dict[str, Any] | None = None


class SnapshotResponse(BaseModel):
    snapshot_id: int
    case_id: str
    state: dict[str, Any]
    payload: dict[str, Any] = Field(default_factory=dict)
    current_node: str | None = None
    next_node: str | None = None
    created_at: str


class AuditEventResponse(BaseModel):
    event_id: str
    case_id: str
    event_type: str
    actor_type: str
    message: str
    payload_json: dict[str, Any] = Field(default_factory=dict)
    created_at: str


class BankingDepositRequest(BaseModel):
    amount: int = Field(gt=0)
    currency: str = "KRW"
    purpose_id: str | None = None
    payer_name: str | None = None
    expected_payer_name: str | None = None


class BankingTransferRequest(BaseModel):
    amount: int = Field(gt=0)
    currency: str = "KRW"
    purpose_id: str
    payee_name: str
    expected_payee_name: str | None = None
    evidence_document_types: list[DocumentType] = Field(default_factory=list)
