from __future__ import annotations

from typing import Any
from uuid import uuid4

from arc_bridge_agent.rules import RuleEngine
from arc_bridge_agent.sample_cases import sample_documents, sample_supplement_documents
from arc_bridge_agent.policy_rag import (
    OpenAIEmbeddingClient,
    PolicyAssessmentService,
    PolicyRetriever,
)
from arc_bridge_agent.schemas import (
    LimitedAccountState,
    OfficerDecision,
    OfficerDecisionRecord,
    OnboardingStatus,
    PlaybookCandidate,
    PolicyRetrievalResult,
    RecoveryAction,
    RetrievedPolicyRef,
    ReviewPacket,
    SupplementRequest,
)
from arc_bridge_agent.workflow.context import audit, case, llm, playbook, save
from arc_bridge_agent.workflow.routes import (
    missing_required_document_types,
    playbook_status_for_findings,
    route_for_officer_decision,
    validation_route,
)


def initialize_case(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    state.onboarding_status = OnboardingStatus.CASE_CREATED
    audit(payload, state, event_type="CASE_INITIALIZED", actor_type="agent", message="Initialized case")
    return save(payload, state)


def record_consent(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    audit(
        payload,
        state,
        event_type="CONSENT_RECORDED",
        actor_type="user",
        message="Recorded privacy and document analysis consent",
        audit_payload=state.consent,
    )
    return save(payload, state)


def select_playbook_candidate(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    selected = playbook(payload)
    state.selected_playbook = selected.playbook_id
    state.playbook_candidate = PlaybookCandidate(
        playbook_id=selected.playbook_id,
        confidence=0.9,
        reasons=[f"self_declared_purpose={state.applicant.self_declared_purpose}"],
    )
    audit(
        payload,
        state,
        event_type="PLAYBOOK_CANDIDATE_SELECTED",
        actor_type="agent",
        message=f"Selected candidate playbook {selected.playbook_id}",
        audit_payload={"playbook_version": selected.version},
    )
    return save(payload, state)


def load_playbook_requirements(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    selected = playbook(payload)
    state.required_documents = selected.required_documents
    audit(
        payload,
        state,
        event_type="PLAYBOOK_REQUIREMENTS_LOADED",
        actor_type="agent",
        message="Loaded playbook requirements",
        audit_payload={"playbook_id": selected.playbook_id, "playbook_version": selected.version},
    )
    return save(payload, state)


def request_required_documents(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    state.onboarding_status = OnboardingStatus.DOCUMENTS_REQUESTED
    audit(
        payload,
        state,
        event_type="REQUIRED_DOCUMENTS_REQUESTED",
        actor_type="agent",
        message="Requested required documents",
        audit_payload={"required_documents": [doc.document_type.value for doc in state.required_documents]},
    )
    return save(payload, state)


def receive_documents(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    if state.documents:
        documents = state.documents
        message = "Received structured documents"
    else:
        state.documents = sample_documents(payload["playbook_id"])
        documents = state.documents
        message = "Received sample documents"
    state.onboarding_status = OnboardingStatus.DOCUMENTS_UPLOADED
    audit(
        payload,
        state,
        event_type="DOCUMENTS_RECEIVED",
        actor_type="user",
        message=message,
        audit_payload={"documents": [doc.document_type.value for doc in documents]},
    )
    return save(payload, state)


def parse_documents(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    state.extracted_fields = [field for doc in state.documents for field in doc.fields]
    state.onboarding_status = OnboardingStatus.DOCUMENTS_PARSED
    audit(
        payload,
        state,
        event_type="DOCUMENT_PARSED",
        actor_type="parser",
        message="Parsed documents into extracted fields",
        audit_payload={"field_count": len(state.extracted_fields)},
    )
    return save(payload, state)


def validate_documents(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    findings = RuleEngine().validate_documents(playbook(payload), state.documents)
    state.validation_findings = findings
    state.onboarding_status = OnboardingStatus.VALIDATION_COMPLETED
    state.playbook_status = playbook_status_for_findings(findings)
    audit(
        payload,
        state,
        event_type="RULE_EVALUATED",
        actor_type="rule_engine",
        message="Validated documents against playbook rules",
        audit_payload={"findings": [finding.model_dump(mode="json") for finding in findings]},
    )
    return save(payload, state)


def route_after_validation(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    route = validation_route(state)
    payload["validation_route"] = route.value
    audit(
        payload,
        state,
        event_type="VALIDATION_ROUTED",
        actor_type="agent",
        message=f"Routed validation result to {route.value}",
        audit_payload={"route": route.value},
    )
    return save(payload, state)


def retrieve_policy_context(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    selected = playbook(payload)
    repository = payload.get("policy_repository")
    if repository is None:
        payload["retrieved_policy_refs"] = []
        audit(
            payload,
            state,
            event_type="POLICY_CONTEXT_RETRIEVED",
            actor_type="agent",
            message="Skipped policy retrieval because no policy repository was configured",
            audit_payload={"retrieved_policy_refs": [], "limitations": ["policy_repository_not_configured"]},
        )
        return save(payload, state)

    retriever = PolicyRetriever(
        repository=repository,
        embedding_client=_policy_embedding_client(payload),
    )
    query = retriever.build_query_from_case(
        state=state,
        playbook=selected,
        findings=state.validation_findings,
    )
    result = retriever.retrieve(case_id=state.case_id, query=query)
    payload["policy_retrieval_id"] = result.retrieval_id
    payload["policy_retrieval_query"] = query
    payload["retrieved_policy_refs"] = [
        ref.model_dump(mode="json") for ref in result.retrieved_policy_refs
    ]
    audit(
        payload,
        state,
        event_type="POLICY_CONTEXT_RETRIEVED",
        actor_type="agent",
        message="Retrieved policy context for officer review",
        audit_payload=result,
    )
    return save(payload, state)


def create_policy_grounded_assessment(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    selected = playbook(payload)
    refs = [
        RetrievedPolicyRef.model_validate(ref)
        for ref in payload.get("retrieved_policy_refs", [])
    ]
    assessment = PolicyAssessmentService(
        reasoning_client=llm(payload),
        repository=payload.get("policy_repository"),
    ).create_assessment(
        state=state,
        playbook=selected,
        findings=state.validation_findings,
        policy_refs=refs,
    )
    state.policy_assessments.append(assessment)
    payload["policy_assessment_id"] = assessment.assessment_id
    audit(
        payload,
        state,
        event_type="POLICY_ASSESSMENT_CREATED",
        actor_type="llm" if refs else "system",
        message="Created policy-grounded assessment for officer review",
        audit_payload=assessment,
    )
    return save(payload, state)


def generate_supplement_request(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    draft = llm(payload).generate_supplement_request(
        case_id=state.case_id,
        findings=state.validation_findings,
        playbook=playbook(payload),
        customer_language="English",
    )
    request = SupplementRequest(
        request_id=f"supplement-{uuid4().hex[:8]}",
        message=draft.message,
        related_findings=draft.related_findings,
    )
    state.supplement_requests.append(request)
    state.onboarding_status = OnboardingStatus.SUPPLEMENT_REQUIRED
    audit(
        payload,
        state,
        event_type="SUPPLEMENT_REQUEST_CREATED",
        actor_type="llm",
        message="Generated structured supplement request",
        audit_payload=draft,
    )
    return save(payload, state)


def receive_supplement_documents(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    missing_document_types = missing_required_document_types(state)
    existing_document_types = {document.document_type for document in state.documents}
    supplement_documents = sample_supplement_documents(
        payload["playbook_id"],
        [
            document_type
            for document_type in missing_document_types
            if document_type not in existing_document_types
        ],
    )
    state.documents.extend(supplement_documents)
    audit(
        payload,
        state,
        event_type="DOCUMENTS_RECEIVED",
        actor_type="user",
        message="Received supplement documents in demo",
        audit_payload={
            "supplement_requests": [request.request_id for request in state.supplement_requests],
            "documents": [document.document_type.value for document in supplement_documents],
        },
    )
    if supplement_documents:
        findings = RuleEngine().validate_documents(playbook(payload), state.documents)
        state.validation_findings = findings
        state.onboarding_status = OnboardingStatus.VALIDATION_COMPLETED
        state.playbook_status = playbook_status_for_findings(findings)
        audit(
            payload,
            state,
            event_type="RULE_EVALUATED",
            actor_type="rule_engine",
            message="Revalidated documents after supplement intake",
            audit_payload={"findings": [finding.model_dump(mode="json") for finding in findings]},
        )
    return save(payload, state)


def create_review_packet(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    selected = playbook(payload)
    policy_assessment = state.policy_assessments[-1] if state.policy_assessments else None
    draft = llm(payload).generate_officer_summary(
        case_id=state.case_id,
        findings=state.validation_findings,
        playbook=selected,
    )
    officer_checkpoints = list(
        dict.fromkeys(
            [
                *draft.officer_checkpoints,
                *(policy_assessment.officer_checkpoints if policy_assessment else []),
            ]
        )
    )
    packet = ReviewPacket(
        packet_id=f"review-{uuid4().hex[:8]}",
        case_id=state.case_id,
        playbook_id=selected.playbook_id,
        playbook_version=selected.version,
        applicant_summary=state.applicant,
        submitted_documents=[doc.document_type for doc in state.documents],
        findings=state.validation_findings,
        officer_checkpoints=officer_checkpoints,
        summary=policy_assessment.summary if policy_assessment else draft.summary,
        evidence_refs=[ref for finding in state.validation_findings for ref in finding.evidence_refs],
        policy_assessment=policy_assessment,
    )
    state.review_packet = packet
    state.onboarding_status = OnboardingStatus.REVIEW_READY
    audit(
        payload,
        state,
        event_type="REVIEW_PACKET_CREATED",
        actor_type="llm",
        message="Created officer review packet",
        audit_payload={"packet": packet.model_dump(mode="json"), "llm_output": draft.model_dump(mode="json")},
    )
    return save(payload, state)


class _NoopEmbeddingClient:
    model = "unavailable"

    def embed(self, text: str) -> list[float]:
        raise RuntimeError("Policy embedding client is not configured.")


def _policy_embedding_client(payload: dict[str, Any]) -> Any:
    if payload.get("policy_embedding_client") is not None:
        return payload["policy_embedding_client"]
    repository = payload.get("policy_repository")
    if repository is not None and not repository.list_policy_chunks():
        return _NoopEmbeddingClient()
    if payload.get("config") is None:
        raise RuntimeError("Policy embedding requires AppConfig or policy_embedding_client.")
    return OpenAIEmbeddingClient(payload["config"])


def wait_for_officer_decision(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    state.onboarding_status = OnboardingStatus.OFFICER_DECISION_PENDING
    # Only the CLI demo plays the officer, and only when no real decision is
    # present. The API runtime stops at the gate before this node, so a
    # decision made by an actual officer is never fabricated or overwritten.
    if payload.get("demo_auto_decisions") and "pending_officer_decision" not in payload:
        payload["pending_officer_decision"] = OfficerDecisionRecord(
            decision_type=OfficerDecision.APPROVED_LIMITED_ACCOUNT,
            decision_reason="Demo officer approved limited-account sandbox activation after review.",
            reviewed_findings=[finding.finding_id for finding in state.validation_findings],
        ).model_dump(mode="json")
    return save(payload, state)


def apply_officer_decision(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    if "pending_officer_decision" not in payload:
        raise RuntimeError("Officer decision is required before applying onboarding decision.")
    decision = OfficerDecisionRecord.model_validate(payload["pending_officer_decision"])
    state.officer_decision = decision
    payload["officer_route"] = route_for_officer_decision(decision).value
    audit(
        payload,
        state,
        event_type="OFFICER_DECISION_RECORDED",
        actor_type="officer",
        message="Recorded human gate decision",
        audit_payload=decision,
    )
    return save(payload, state)


def manual_review(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    state.onboarding_status = OnboardingStatus.MANUAL_REVIEW
    audit(payload, state, event_type="RULE_EVALUATED", actor_type="system", message="Case moved to manual review")
    return save(payload, state)


def reject_case(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    state.onboarding_status = OnboardingStatus.REJECTED
    audit(payload, state, event_type="CASE_COMPLETED", actor_type="system", message="Case rejected")
    return save(payload, state)


def activate_limited_account_mock(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    if state.officer_decision is None:
        raise RuntimeError("Officer decision is required before limited-account activation.")
    state.limited_account = _issue_limited_account(payload, state)
    state.onboarding_status = OnboardingStatus.LIMITED_ACCOUNT_ACTIVE
    audit(
        payload,
        state,
        event_type="LIMITED_ACCOUNT_ACTIVATED",
        actor_type="agent",
        message="Activated limited account",
        audit_payload=state.limited_account,
    )
    return save(payload, state)


def _issue_limited_account(payload: dict[str, Any], state) -> LimitedAccountState:
    # The API runtime carries the repository, so the workflow issues the one
    # real banking account both the customer UI and the banking service use.
    # The CLI demo has no banking store and keeps a state-only mock account.
    repository = payload.get("policy_repository")
    if repository is None or not hasattr(repository, "create_banking_account"):
        return LimitedAccountState(
            account_id=f"limited-{uuid4().hex[:8]}",
            status="ACTIVE_MOCK",
            daily_transfer_limit=3_000_000,
        )
    account = repository.create_banking_account(case_id=state.case_id)
    return LimitedAccountState(
        account_id=account.account_id,
        status=account.status,
        daily_transfer_limit=account.daily_transfer_limit,
    )
