from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Literal
from uuid import uuid4

from pydantic import AliasChoices, BaseModel, Field, model_validator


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


class SettlementStatus(str, Enum):
    ACTIVE = "ACTIVE"
    WAITING_REVIEW = "WAITING_REVIEW"
    COMPLETED = "COMPLETED"
    TERMINATED = "TERMINATED"


class TransactionPurposeStatus(str, Enum):
    PLANNED = "PLANNED"
    EVIDENCE_MISSING = "EVIDENCE_MISSING"
    READY = "READY"
    EXCEPTION = "EXCEPTION"
    WAITING_REVIEW = "WAITING_REVIEW"
    RESOLVED = "RESOLVED"


class TransactionEventType(str, Enum):
    TRANSFER = "TRANSFER"
    DEPOSIT = "DEPOSIT"
    REMITTANCE = "REMITTANCE"
    CARD_PAYMENT = "CARD_PAYMENT"


class TransactionSandboxResult(str, Enum):
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    PENDING_REVIEW = "PENDING_REVIEW"


class ExceptionDecision(str, Enum):
    APPROVE_EXCEPTION = "APPROVE_EXCEPTION"
    REQUEST_SUPPLEMENT = "REQUEST_SUPPLEMENT"
    MANUAL_REVIEW = "MANUAL_REVIEW"
    REJECT_TRANSACTION = "REJECT_TRANSACTION"


class ConversionDecision(str, Enum):
    APPROVED_CONVERSION = "APPROVED_CONVERSION"
    REQUEST_SUPPLEMENT = "REQUEST_SUPPLEMENT"
    MANUAL_REVIEW = "MANUAL_REVIEW"
    REJECTED = "REJECTED"


class RouteKey(str, Enum):
    SUPPLEMENT_REQUIRED = "supplement_required"
    OFFICER_REVIEW_REQUIRED = "officer_review_required"
    MANUAL_REVIEW_REQUIRED = "manual_review_required"
    REVIEW_READY = "review_ready"
    REQUEST_SUPPLEMENT = "request_supplement"
    MANUAL_REVIEW = "manual_review"
    REJECTED = "rejected"
    APPROVED_LIMITED_ACCOUNT = "approved_limited_account"
    TRANSACTION_NORMAL = "transaction_normal"
    USER_SUPPLEMENT_REQUIRED = "user_supplement_required"
    CONVERSION_APPROVED = "conversion_approved"
    CONVERSION_SUPPLEMENT_REQUIRED = "conversion_supplement_required"
    CONVERSION_MANUAL_REVIEW = "conversion_manual_review"
    CONVERSION_REJECTED = "conversion_rejected"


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
    finding_id: str = Field(default_factory=lambda: f"finding-{uuid4().hex[:8]}")
    finding_type: str
    severity: str
    message: str
    rule_id: str
    rule_version: str
    default_route: RouteKey | str = RouteKey.REVIEW_READY
    affected_documents: list[str] = Field(default_factory=list)
    affected_fields: list[str] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)
    recommended_action: str
    requires_officer_review: bool = False
    requires_manual_review: bool = False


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


class AmountRange(BaseModel):
    min: int = 0
    max: int = 0
    currency: str = "KRW"


class TransactionPurposeConfig(BaseModel):
    purpose_id: str
    display_name: str
    expected_week: int = Field(ge=1, le=8)
    expected_amount_range: AmountRange = Field(default_factory=AmountRange)
    required_evidence: list[DocumentType] = Field(default_factory=list)
    allowed_payees: dict[str, Any] = Field(default_factory=dict)
    risk_signals: list[str] = Field(default_factory=list)
    recovery_actions: list[str] = Field(default_factory=list)
    human_gate_triggers: list[str] = Field(default_factory=list)
    # Raises the per-transfer limit above the account's daily limit for this
    # purpose (e.g. tuition invoices routinely exceed the base limit).
    daily_limit_override: int | None = None


class SettlementModeConfig(BaseModel):
    duration_weeks: int = 8
    transaction_purposes: dict[str, TransactionPurposeConfig] = Field(default_factory=dict)


class PlaybookConfig(BaseModel):
    playbook_id: str
    version: str
    display_name: str
    candidate_conditions: dict[str, Any] = Field(default_factory=dict)
    accepted_visa_types: list[str] = Field(default_factory=list)
    required_documents: list[RequiredDocument] = Field(default_factory=list)
    field_extraction: dict[str, list[str]] = Field(default_factory=dict)
    primary_transaction_purposes: list[str] = Field(default_factory=list)
    settlement_mode: SettlementModeConfig = Field(default_factory=SettlementModeConfig)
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


PROHIBITED_DECISION_PHRASES = [
    "approved",
    "rejected",
    "blocked",
    "safe",
    "suspicious",
    "fraud",
    "account will be opened",
    "transaction is allowed",
]


class PolicyDocument(BaseModel):
    policy_id: str
    title: str
    source_type: str
    source_url: str | None = None
    source_note: str | None = None
    source_path: str | None = None
    version: str
    effective_date: str | None = None
    accessed_at: str | None = None
    content_hash: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class PolicyChunk(BaseModel):
    chunk_id: str
    policy_id: str
    section: str
    text: str
    embedding: list[float] = Field(default_factory=list)
    token_count: int = 0
    metadata: dict[str, Any] = Field(default_factory=dict)


class RetrievedPolicyRef(BaseModel):
    chunk_id: str
    policy_id: str
    title: str
    section: str
    quote: str
    relevance_score: float
    source_type: str
    source_url: str | None = None
    source_path: str | None = None
    version: str


class PolicyRetrievalResult(BaseModel):
    retrieval_id: str = Field(default_factory=lambda: f"retrieval-{uuid4().hex[:8]}")
    case_id: str
    query: str
    top_k: int = 5
    score_threshold: float = 0.25
    retrieved_policy_refs: list[RetrievedPolicyRef] = Field(default_factory=list)
    embedding_model: str = "unknown"


class PolicyGroundedAssessment(BaseModel):
    assessment_id: str = Field(default_factory=lambda: f"policy-assessment-{uuid4().hex[:8]}")
    case_id: str
    playbook_id: str
    assessment_context: Literal["onboarding_review", "transaction_exception"] = "onboarding_review"
    transaction_id: str | None = None
    event_id: str | None = None
    purpose_id: str | None = None
    prompt_version: str = "1.0.0"
    model: str = "unknown"
    confidence: float = Field(ge=0, le=1)
    rationale: str
    source_refs: list[str] = Field(default_factory=list)
    prohibited_decision_claims: list[str] = Field(default_factory=list)
    related_finding_ids: list[str] = Field(default_factory=list)
    retrieved_policy_refs: list[RetrievedPolicyRef] = Field(default_factory=list)
    summary: str
    officer_checkpoints: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def record_prohibited_decision_claims(self) -> "PolicyGroundedAssessment":
        text = " ".join(_string_values(self.__dict__)).lower()
        found = [phrase for phrase in PROHIBITED_DECISION_PHRASES if phrase in text]
        self.prohibited_decision_claims = sorted(
            set(self.prohibited_decision_claims).union(found)
        )
        return self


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
    policy_assessment: PolicyGroundedAssessment | None = None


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
    # Renamed from weekly_limit: the value has always been the daily
    # transfer limit. The alias keeps legacy snapshots loadable.
    daily_transfer_limit: int = Field(
        validation_alias=AliasChoices("daily_transfer_limit", "weekly_limit"),
    )


class SettlementTimelineItem(BaseModel):
    week: int = Field(ge=1, le=8)
    focus: str
    purpose_id: str | None = None
    required_evidence: list[DocumentType] = Field(default_factory=list)


class TransactionPurposeState(BaseModel):
    purpose_id: str
    display_name: str
    expected_week: int = Field(ge=1, le=8)
    expected_amount_range: AmountRange = Field(default_factory=AmountRange)
    required_evidence: list[DocumentType] = Field(default_factory=list)
    linked_documents: list[str] = Field(default_factory=list)
    allowed_payees: dict[str, Any] = Field(default_factory=dict)
    risk_signals: list[str] = Field(default_factory=list)
    recovery_actions: list[str] = Field(default_factory=list)
    human_gate_triggers: list[str] = Field(default_factory=list)
    status: TransactionPurposeStatus = TransactionPurposeStatus.PLANNED


class SettlementPlan(BaseModel):
    case_id: str | None = None
    playbook_id: str | None = None
    duration_weeks: int = 8
    start_date: datetime | None = None
    end_date: datetime | None = None
    transaction_purposes: list[TransactionPurposeState] = Field(default_factory=list)
    timeline: list[SettlementTimelineItem] = Field(default_factory=list)
    active_risk_signals: list[str] = Field(default_factory=list)
    status: SettlementStatus = SettlementStatus.ACTIVE


class TransactionEvent(BaseModel):
    event_id: str = Field(default_factory=lambda: f"tx-{uuid4().hex[:8]}")
    transaction_id: str | None = None
    case_id: str | None = None
    playbook_id: str | None = None
    purpose_id: str | None = None
    purpose: str | None = None
    event_type: TransactionEventType = TransactionEventType.TRANSFER
    amount: int
    currency: str = "KRW"
    limit: int = 0
    payee_name: str | None = None
    expected_payee_name: str | None = None
    payer_name: str | None = None
    expected_payer_name: str | None = None
    recipient_name: str | None = None
    expected_recipient_name: str | None = None
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    sandbox_fixture_id: str | None = None
    sandbox_result: TransactionSandboxResult = TransactionSandboxResult.PENDING_REVIEW
    sandbox_reason_codes: list[str] = Field(default_factory=list)
    raw_payload_ref: str | None = None
    evidence_document_types: list[DocumentType] = Field(default_factory=list)


class TransactionExceptionResult(BaseModel):
    transaction_id: str
    event_id: str | None = None
    purpose_id: str | None = None
    default_route: RouteKey | str = RouteKey.TRANSACTION_NORMAL
    risk_signals: list[str] = Field(default_factory=list)
    recommended_actions: list[str] = Field(default_factory=list)
    findings: list[TransactionExceptionFinding] = Field(default_factory=list)
    requires_officer_review: bool = False
    requires_manual_review: bool = False


class RecoveryAction(BaseModel):
    action_id: str
    transaction_id: str
    actions: list[str]
    explanation: str


class TransactionEvidenceCheck(BaseModel):
    check_id: str = Field(default_factory=lambda: f"evidence-check-{uuid4().hex[:8]}")
    event_id: str
    purpose_id: str
    required_evidence: list[DocumentType] = Field(default_factory=list)
    linked_documents: list[str] = Field(default_factory=list)
    missing_evidence: list[DocumentType] = Field(default_factory=list)
    default_route: RouteKey | str = RouteKey.TRANSACTION_NORMAL


class TransactionExceptionFinding(BaseModel):
    finding_id: str = Field(default_factory=lambda: f"tx-finding-{uuid4().hex[:8]}")
    finding_type: str
    severity: str
    message: str
    rule_id: str
    rule_version: str
    default_route: RouteKey | str
    evidence_refs: list[str] = Field(default_factory=list)
    recommended_action: str
    requires_officer_review: bool = False
    requires_manual_review: bool = False


class ExceptionReviewPacket(BaseModel):
    packet_id: str
    case_id: str
    event_id: str
    findings: list[TransactionExceptionFinding] = Field(default_factory=list)
    recommended_actions: list[str] = Field(default_factory=list)
    summary: str
    evidence_refs: list[str] = Field(default_factory=list)
    policy_assessment: PolicyGroundedAssessment | None = None


class ExceptionReviewDecision(BaseModel):
    decision_id: str
    case_id: str
    event_id: str
    decision: ExceptionDecision
    officer_notes: str = ""
    required_followups: list[str] = Field(default_factory=list)
    decided_by: str = "officer-demo"
    decided_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ConversionPacket(BaseModel):
    packet_id: str
    case_id: str
    comparison_result: str
    officer_checkpoints: list[str] = Field(default_factory=list)


class ConversionDecisionRecord(BaseModel):
    decision_id: str
    case_id: str
    decision: ConversionDecision
    decision_reason: str
    decided_by: str = "officer-demo"
    decided_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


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
    transaction_evidence_checks: list[TransactionEvidenceCheck] = Field(default_factory=list)
    transaction_exception_results: list[TransactionExceptionResult] = Field(default_factory=list)
    recovery_actions: list[RecoveryAction] = Field(default_factory=list)
    exception_review_packets: list[ExceptionReviewPacket] = Field(default_factory=list)
    exception_review_decisions: list[ExceptionReviewDecision] = Field(default_factory=list)
    arc_document: ParsedDocument | None = None
    conversion_packet: ConversionPacket | None = None
    conversion_decision: ConversionDecisionRecord | None = None
    policy_assessments: list[PolicyGroundedAssessment] = Field(default_factory=list)
    audit_refs: list[str] = Field(default_factory=list)


class LLMOutputBase(BaseModel):
    output_id: str = Field(default_factory=lambda: f"llm-output-{uuid4().hex[:8]}")
    case_id: str = "case-unknown"
    prompt_version: str = "1.0.0"
    model: str = "unknown"
    confidence: float = Field(ge=0, le=1)
    rationale: str
    source_refs: list[str] = Field(default_factory=list)
    prohibited_decision_claims: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def record_prohibited_decision_claims(self) -> "LLMOutputBase":
        text = " ".join(_string_values(self.__dict__)).lower()
        found = [phrase for phrase in PROHIBITED_DECISION_PHRASES if phrase in text]
        self.prohibited_decision_claims = sorted(
            set(self.prohibited_decision_claims).union(found)
        )
        return self


class IntentClassification(LLMOutputBase):
    intent: str


class DocumentFieldExtractionDraft(LLMOutputBase):
    document_id: str
    document_type: DocumentType
    field_candidates: list[ExtractedField] = Field(default_factory=list)


class EvidenceComparisonDraft(LLMOutputBase):
    comparison_type: str
    explanation: str
    matched: bool
    requires_officer_review: bool = True


class SupplementRequestDraft(LLMOutputBase):
    message: str
    requested_documents: list[DocumentType] = Field(default_factory=list)
    related_findings: list[str] = Field(default_factory=list)


class OfficerReviewSummaryDraft(LLMOutputBase):
    summary: str
    officer_checkpoints: list[str] = Field(default_factory=list)
    finding_ids: list[str] = Field(default_factory=list)


class RecoveryActionDraft(LLMOutputBase):
    explanation: str
    actions: list[str] = Field(default_factory=list)
    risk_signals: list[str] = Field(default_factory=list)


def _string_values(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [item for child in value.values() for item in _string_values(child)]
    if isinstance(value, list | tuple | set):
        return [item for child in value for item in _string_values(child)]
    if isinstance(value, BaseModel):
        return _string_values(value.__dict__)
    return []

