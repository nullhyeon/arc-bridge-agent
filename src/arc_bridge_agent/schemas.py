from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class DocumentType(str, Enum):
    PASSPORT = "passport"
    VISA = "visa"
    ADMISSION_LETTER = "admission_letter"
    TUITION_INVOICE = "tuition_invoice"
    RESIDENCE_PROOF = "residence_proof"
    EMPLOYMENT_CONTRACT = "employment_contract"
    WORKPLACE_CONFIRMATION = "workplace_confirmation"
    LEASE_CONTRACT = "lease_contract"
    LANDLORD_ACCOUNT = "landlord_account"
    ARC = "arc"


class OnboardingStatus(str, Enum):
    CASE_CREATED = "CASE_CREATED"
    DOCUMENTS_REQUESTED = "DOCUMENTS_REQUESTED"
    DOCUMENTS_UPLOADED = "DOCUMENTS_UPLOADED"
    DOCUMENTS_PARSED = "DOCUMENTS_PARSED"
    VALIDATION_COMPLETED = "VALIDATION_COMPLETED"
    SUPPLEMENT_REQUIRED = "SUPPLEMENT_REQUIRED"
    REVIEW_READY = "REVIEW_READY"
    OFFICER_DECISION_PENDING = "OFFICER_DECISION_PENDING"
    LIMITED_ACCOUNT_ACTIVE = "LIMITED_ACCOUNT_ACTIVE"
    SETTLEMENT_MODE_ACTIVE = "SETTLEMENT_MODE_ACTIVE"
    EXCEPTION_RECOVERY_REQUIRED = "EXCEPTION_RECOVERY_REQUIRED"
    ARC_CONVERSION_READY = "ARC_CONVERSION_READY"
    COMPLETED = "COMPLETED"
    REJECTED = "REJECTED"
    MANUAL_REVIEW = "MANUAL_REVIEW"


class PlaybookStatus(str, Enum):
    CANDIDATE = "CANDIDATE"
    VERIFIED = "VERIFIED"
    NEEDS_SUPPLEMENT = "NEEDS_SUPPLEMENT"
    NEEDS_OFFICER_CONFIRMATION = "NEEDS_OFFICER_CONFIRMATION"
    MISMATCHED = "MISMATCHED"
    MANUAL_REVIEW_REQUIRED = "MANUAL_REVIEW_REQUIRED"


class OfficerDecision(str, Enum):
    APPROVED_LIMITED_ACCOUNT = "APPROVED_LIMITED_ACCOUNT"
    REQUEST_SUPPLEMENT = "REQUEST_SUPPLEMENT"
    MANUAL_REVIEW = "MANUAL_REVIEW"
    REJECTED = "REJECTED"
    APPROVED_CONVERSION = "APPROVED_CONVERSION"


class ExtractedField(BaseModel):
    document_id: str
    document_type: DocumentType
    field_name: str
    value: str
    confidence: float = Field(ge=0, le=1)
    evidence_ref: str
    page_number: int | None = None


class ParsedDocument(BaseModel):
    document_id: str
    document_type: DocumentType
    fields: list[ExtractedField] = Field(default_factory=list)
    raw_text_ref: str | None = None

    def field_value(self, field_name: str) -> str | None:
        for field in self.fields:
            if field.field_name == field_name:
                return field.value
        return None


class DocumentMetadata(BaseModel):
    document_id: str
    document_type: DocumentType
    file_hash: str | None = None
    storage_ref: str | None = None
    parser_name: str | None = None
    parser_version: str | None = None


class ValidationFinding(BaseModel):
    finding_type: str
    severity: str
    message: str
    rule_id: str
    rule_version: str
    affected_documents: list[str] = Field(default_factory=list)
    affected_fields: list[str] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)
    recommended_action: str
    requires_officer_review: bool = False


class ApplicantSummary(BaseModel):
    full_name: str
    birth_date: str | None = None
    nationality: str | None = None
    arrival_date: str | None = None
    self_declared_purpose: str
    requested_financial_tasks: list[str] = Field(default_factory=list)


class ConsentState(BaseModel):
    document_analysis: bool = True
    privacy_processing: bool = True
    recorded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class PlaybookCandidate(BaseModel):
    playbook_id: str
    confidence: float = Field(ge=0, le=1)
    reasons: list[str] = Field(default_factory=list)


class RequiredDocument(BaseModel):
    document_type: DocumentType
    purpose: str
    required: bool = True


class TransactionPurposeConfig(BaseModel):
    display_name: str
    required_evidence: list[DocumentType] = Field(default_factory=list)
    risk_signals: list[str] = Field(default_factory=list)
    recovery_actions: list[str] = Field(default_factory=list)


class PlaybookConfig(BaseModel):
    playbook_id: str
    version: str
    display_name: str
    candidate_conditions: dict[str, Any] = Field(default_factory=dict)
    accepted_visa_types: list[str] = Field(default_factory=list)
    required_documents: list[RequiredDocument] = Field(default_factory=list)
    field_extraction: dict[str, list[str]] = Field(default_factory=dict)
    primary_transaction_purposes: list[str] = Field(default_factory=list)
    transaction_purposes: dict[str, TransactionPurposeConfig] = Field(default_factory=dict)
    key_risk_signals: list[str] = Field(default_factory=list)
    default_recovery_actions: list[str] = Field(default_factory=list)
    allowed_action_set: list[str] = Field(default_factory=list)
    officer_checkpoints: list[str] = Field(default_factory=list)


class SupplementRequest(BaseModel):
    request_id: str
    message: str
    related_findings: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ReviewPacket(BaseModel):
    packet_id: str
    case_id: str
    playbook_id: str
    playbook_version: str
    applicant_summary: ApplicantSummary
    submitted_documents: list[DocumentType]
    findings: list[ValidationFinding]
    officer_checkpoints: list[str]
    summary: str
    evidence_refs: list[str] = Field(default_factory=list)


class OfficerDecisionRecord(BaseModel):
    decision_type: OfficerDecision
    decision_reason: str
    reviewed_findings: list[str] = Field(default_factory=list)
    override_reason: str | None = None
    decided_by: str = "officer-demo"
    decided_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class LimitedAccountState(BaseModel):
    account_id: str
    status: str
    weekly_limit: int


class SettlementPlan(BaseModel):
    duration_weeks: int = 8
    transaction_purposes: list[str] = Field(default_factory=list)
    timeline: list[dict[str, Any]] = Field(default_factory=list)


class TransactionEvent(BaseModel):
    transaction_id: str
    purpose: str
    amount: int
    limit: int
    recipient_name: str | None = None
    expected_recipient_name: str | None = None
    evidence_document_types: list[DocumentType] = Field(default_factory=list)


class TransactionExceptionResult(BaseModel):
    transaction_id: str
    risk_signals: list[str] = Field(default_factory=list)
    recommended_actions: list[str] = Field(default_factory=list)
    requires_officer_review: bool = False


class RecoveryAction(BaseModel):
    action_id: str
    transaction_id: str
    actions: list[str]
    explanation: str


class ConversionPacket(BaseModel):
    packet_id: str
    case_id: str
    comparison_result: str
    officer_checkpoints: list[str] = Field(default_factory=list)


class AuditEvent(BaseModel):
    event_id: str
    case_id: str
    event_type: str
    actor_type: str
    message: str
    payload: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class CaseState(BaseModel):
    case_id: str
    applicant: ApplicantSummary
    consent: ConsentState = Field(default_factory=ConsentState)
    onboarding_status: OnboardingStatus = OnboardingStatus.CASE_CREATED
    playbook_candidate: PlaybookCandidate | None = None
    playbook_status: PlaybookStatus = PlaybookStatus.CANDIDATE
    selected_playbook: str | None = None
    required_documents: list[RequiredDocument] = Field(default_factory=list)
    documents: list[ParsedDocument] = Field(default_factory=list)
    extracted_fields: list[ExtractedField] = Field(default_factory=list)
    validation_findings: list[ValidationFinding] = Field(default_factory=list)
    supplement_requests: list[SupplementRequest] = Field(default_factory=list)
    review_packet: ReviewPacket | None = None
    officer_decision: OfficerDecisionRecord | None = None
    limited_account: LimitedAccountState | None = None
    settlement_plan: SettlementPlan | None = None
    transaction_events: list[TransactionEvent] = Field(default_factory=list)
    recovery_actions: list[RecoveryAction] = Field(default_factory=list)
    arc_document: ParsedDocument | None = None
    conversion_packet: ConversionPacket | None = None
    audit_refs: list[str] = Field(default_factory=list)


class IntentClassification(BaseModel):
    intent: str
    confidence: float = Field(ge=0, le=1)
    rationale: str

