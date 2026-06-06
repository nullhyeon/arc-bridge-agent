from __future__ import annotations

from pathlib import Path

from arc_bridge_agent.persistence.database import (
    create_database_engine,
    create_session_factory,
    initialize_database,
)
from arc_bridge_agent.persistence.repositories import ArcBridgeRepository
from arc_bridge_agent.playbooks import load_playbook
from arc_bridge_agent.policy_rag import (
    PolicyAssessmentService,
    PolicyIngestionService,
    PolicyRetriever,
    TransactionPolicyRagService,
    cosine_similarity,
)
from arc_bridge_agent.banking import BankingSandbox
from arc_bridge_agent.rules import RuleEngine
from arc_bridge_agent.sample_cases import sample_applicant
from arc_bridge_agent.schemas import (
    CaseState,
    OfficerReviewSummaryDraft,
    PolicyGroundedAssessment,
    ReviewPacket,
    RouteKey,
    RetrievedPolicyRef,
    ValidationFinding,
)
from arc_bridge_agent.workflow.nodes.onboarding import create_review_packet


class FakeEmbeddingClient:
    model = "fake-embedding"

    def __init__(self):
        self.calls: list[str] = []

    def embed(self, text: str) -> list[float]:
        self.calls.append(text)
        lowered = text.lower()
        terms = [
            "student",
            "name",
            "mismatch",
            "residence",
            "proof",
            "salary",
            "payee",
            "remittance",
            "housing",
            "deposit",
            "transfer",
            "exception",
            "pending",
            "review",
            "limit",
            "lease",
            "recipient",
            "evidence",
        ]
        return [1.0 if term in lowered else 0.0 for term in terms]


class FakeReasoningClient:
    def generate_policy_grounded_assessment(self, *, case_id, playbook, findings, policy_refs):
        return PolicyGroundedAssessment(
            assessment_id="assessment-1",
            case_id=case_id,
            playbook_id=playbook.playbook_id,
            model="fake-model",
            confidence=0.8,
            rationale="assessment grounded only in retrieved policy refs",
            source_refs=[ref.chunk_id for ref in policy_refs],
            related_finding_ids=[finding.finding_id for finding in findings],
            retrieved_policy_refs=policy_refs,
            summary="Policy refs indicate officer review checkpoints for this case.",
            officer_checkpoints=["Compare submitted documents with retrieved policy refs."],
            limitations=[],
        )

    def generate_officer_summary(self, *, case_id, findings, playbook):
        return OfficerReviewSummaryDraft(
            case_id=case_id,
            model="fake-model",
            confidence=0.9,
            rationale="summary based on findings",
            source_refs=[finding.finding_id for finding in findings],
            summary="Officer should review the case findings.",
            officer_checkpoints=playbook.officer_checkpoints,
            finding_ids=[finding.finding_id for finding in findings],
        )


def repository_for(tmp_path: Path) -> ArcBridgeRepository:
    engine = create_database_engine(f"sqlite:///{tmp_path / 'policy.sqlite3'}")
    initialize_database(engine)
    return ArcBridgeRepository(create_session_factory(engine))


def name_mismatch_finding() -> ValidationFinding:
    return ValidationFinding(
        finding_id="finding-name-1",
        finding_type="NAME_MISMATCH",
        severity="medium",
        message="Passport and admission letter names differ in order.",
        rule_id="name_consistency",
        rule_version="1.0.0",
        default_route=RouteKey.OFFICER_REVIEW_REQUIRED,
        affected_documents=["passport", "admission_letter"],
        affected_fields=["full_name", "student_name"],
        evidence_refs=["passport:full_name", "admission:student_name"],
        recommended_action="officer_review",
        requires_officer_review=True,
    )


def test_policy_markdown_ingest_stores_documents_chunks_and_prevents_duplicates(tmp_path: Path):
    repository = repository_for(tmp_path)
    embedding = FakeEmbeddingClient()
    service = PolicyIngestionService(repository=repository, embedding_client=embedding)

    first = service.ingest_directory(Path("policy_corpus"))
    second = service.ingest_directory(Path("policy_corpus"))

    documents = repository.list_policy_documents()
    chunks = repository.list_policy_chunks()

    assert len(first) == 6
    assert len(second) == 6
    assert len(documents) == 6
    assert len(chunks) > 6
    assert all(chunk.embedding_json for chunk in chunks)


def test_cosine_similarity_and_name_mismatch_retrieval(tmp_path: Path):
    repository = repository_for(tmp_path)
    embedding = FakeEmbeddingClient()
    PolicyIngestionService(repository=repository, embedding_client=embedding).ingest_directory(
        Path("policy_corpus")
    )

    result = PolicyRetriever(repository=repository, embedding_client=embedding).retrieve(
        case_id="case-1",
        query="student name mismatch admission letter passport",
        top_k=3,
        score_threshold=0.1,
    )

    assert cosine_similarity([1, 0, 1], [1, 0, 1]) == 1.0
    assert result.retrieved_policy_refs
    assert any("mismatch" in ref.section.lower() or "name" in ref.quote.lower() for ref in result.retrieved_policy_refs)
    assert repository.list_policy_retrieval_logs("case-1")


def test_missing_residence_proof_retrieval(tmp_path: Path):
    repository = repository_for(tmp_path)
    embedding = FakeEmbeddingClient()
    PolicyIngestionService(repository=repository, embedding_client=embedding).ingest_directory(
        Path("policy_corpus")
    )

    result = PolicyRetriever(repository=repository, embedding_client=embedding).retrieve(
        case_id="case-2",
        query="student missing residence proof supplement required",
        top_k=5,
        score_threshold=0.1,
    )

    assert any("residence" in ref.quote.lower() or "proof" in ref.quote.lower() for ref in result.retrieved_policy_refs)


def test_empty_corpus_retrieval_returns_limitation_without_embedding_call(tmp_path: Path):
    repository = repository_for(tmp_path)
    embedding = FakeEmbeddingClient()

    result = PolicyRetriever(repository=repository, embedding_client=embedding).retrieve(
        case_id="case-empty",
        query="student name mismatch",
    )

    assert result.retrieved_policy_refs == []
    assert embedding.calls == []
    assert repository.list_policy_retrieval_logs("case-empty")


def test_policy_assessment_schema_and_no_hallucinated_policy_without_refs():
    state = CaseState(case_id="case-1", applicant=sample_applicant("student"))
    playbook = load_playbook("student")
    assessment = PolicyAssessmentService(reasoning_client=FakeReasoningClient()).create_assessment(
        state=state,
        playbook=playbook,
        findings=[name_mismatch_finding()],
        policy_refs=[],
    )

    assert isinstance(assessment, PolicyGroundedAssessment)
    assert assessment.retrieved_policy_refs == []
    assert assessment.limitations
    assert "approved" not in assessment.summary.lower()
    assert assessment.prohibited_decision_claims == []


def test_policy_assessment_uses_retrieved_refs():
    state = CaseState(case_id="case-1", applicant=sample_applicant("student"))
    playbook = load_playbook("student")
    ref = RetrievedPolicyRef(
        chunk_id="chunk-1",
        policy_id="document_mismatch_review_policy",
        title="Document mismatch review",
        section="Section MM-001: name order",
        quote="Name order differences require officer review.",
        relevance_score=0.9,
        source_type="mock",
        source_path="policy_corpus/document_mismatch_review_policy.md",
        version="2026-06-05",
    )

    assessment = PolicyAssessmentService(reasoning_client=FakeReasoningClient()).create_assessment(
        state=state,
        playbook=playbook,
        findings=[name_mismatch_finding()],
        policy_refs=[ref],
    )

    assert assessment.retrieved_policy_refs == [ref]
    assert assessment.officer_checkpoints
    assert assessment.related_finding_ids == ["finding-name-1"]


def test_transaction_policy_rag_builds_query_and_assessment_context(tmp_path: Path):
    repository = repository_for(tmp_path)
    embedding = FakeEmbeddingClient()
    PolicyIngestionService(repository=repository, embedding_client=embedding).ingest_directory(
        Path("policy_corpus")
    )
    state = CaseState(case_id="case-transaction", applicant=sample_applicant("student"))
    playbook = load_playbook("student")
    event = BankingSandbox().create_transaction_event(
        "student_housing_deposit_failed",
        case_id=state.case_id,
    )
    exception_result = RuleEngine().classify_transaction_exception(
        playbook,
        event.model_dump(mode="json"),
    )
    service = TransactionPolicyRagService(
        repository=repository,
        embedding_client=embedding,
        reasoning_client=FakeReasoningClient(),
    )

    query = service.build_query_from_transaction_exception(
        state=state,
        playbook=playbook,
        event=event,
        exception_result=exception_result,
    )
    retrieval = service.retrieve_transaction_policy_context(
        state=state,
        playbook=playbook,
        event=event,
        exception_result=exception_result,
    )
    assessment = service.create_transaction_exception_assessment(
        state=state,
        playbook=playbook,
        event=event,
        exception_result=exception_result,
        policy_refs=retrieval.retrieved_policy_refs,
    )

    assert "transaction_exception" in query
    assert "PENDING_REVIEW" in query
    assert "housing_deposit" in query
    assert "lease_contract" in query
    assert retrieval.retrieved_policy_refs
    assert any(
        "TX-002" in ref.section or "TX-007" in ref.section
        for ref in retrieval.retrieved_policy_refs
    )
    assert assessment.assessment_context == "transaction_exception"
    assert assessment.transaction_id == exception_result.transaction_id
    assert assessment.event_id == exception_result.event_id
    assert assessment.purpose_id == "housing_deposit"
    assert assessment.retrieved_policy_refs == retrieval.retrieved_policy_refs
    saved = repository.list_policy_assessments(state.case_id)
    assert saved[-1].assessment_json["assessment_context"] == "transaction_exception"


def test_review_packet_includes_policy_assessment_and_does_not_set_human_decision():
    playbook = load_playbook("student")
    assessment = PolicyGroundedAssessment(
        assessment_id="assessment-1",
        case_id="case-1",
        playbook_id="student",
        model="fake-model",
        confidence=0.8,
        rationale="policy refs summarized for review",
        source_refs=["chunk-1"],
        related_finding_ids=["finding-name-1"],
        retrieved_policy_refs=[],
        summary="Policy evidence should be reviewed by an officer.",
        officer_checkpoints=["Check policy refs."],
        limitations=["No approval decision is made."],
    )
    state = CaseState(
        case_id="case-1",
        applicant=sample_applicant("student"),
        selected_playbook="student",
        validation_findings=[name_mismatch_finding()],
        policy_assessments=[assessment],
    )
    payload = {
        "state": state.model_dump(mode="json"),
        "playbook_id": "student",
        "reasoning_client": FakeReasoningClient(),
        "audit_logger": NoopAuditLogger(),
    }

    result = create_review_packet(payload)
    next_state = CaseState.model_validate(result["state"])

    assert isinstance(next_state.review_packet, ReviewPacket)
    assert next_state.review_packet.policy_assessment == assessment
    assert next_state.officer_decision is None
    assert playbook.playbook_id == next_state.review_packet.playbook_id


class NoopAuditLogger:
    def log(self, *, case_id, event_type, actor_type, message, payload=None):
        class Event:
            event_id = "audit-1"

        return Event()
