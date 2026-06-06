from __future__ import annotations

import hashlib
import math
import re
from pathlib import Path
from typing import Any

import yaml
from openai import OpenAI

from arc_bridge_agent.config import AppConfig
from arc_bridge_agent.persistence.repositories import ArcBridgeRepository
from arc_bridge_agent.schemas import (
    CaseState,
    PlaybookConfig,
    PolicyDocument,
    PolicyGroundedAssessment,
    PolicyRetrievalResult,
    RetrievedPolicyRef,
    TransactionEvent,
    TransactionExceptionResult,
    ValidationFinding,
)


DEFAULT_EMBEDDING_MODEL = "text-embedding-3-small"
DEFAULT_TOP_K = 5
DEFAULT_SCORE_THRESHOLD = 0.25
PROMPT_VERSION = "1.0.0"


class OpenAIEmbeddingClient:
    def __init__(self, config: AppConfig, *, model: str | None = None):
        self.client = OpenAI(api_key=config.openai_api_key, timeout=45.0)
        self.model = model or _embedding_model_from_env() or DEFAULT_EMBEDDING_MODEL

    def embed(self, text: str) -> list[float]:
        response = self.client.embeddings.create(model=self.model, input=text)
        return list(response.data[0].embedding)


class PolicyIngestionService:
    def __init__(self, *, repository: ArcBridgeRepository, embedding_client: Any):
        self.repository = repository
        self.embedding_client = embedding_client

    def ingest_directory(self, directory: str | Path) -> list[PolicyDocument]:
        root = Path(directory)
        documents: list[PolicyDocument] = []
        for path in sorted(root.glob("*.md")):
            if path.name.lower() == "readme.md":
                continue
            documents.append(self.ingest_markdown_file(path))
        return documents

    def ingest_markdown_file(self, path: str | Path) -> PolicyDocument:
        markdown_path = Path(path)
        text = markdown_path.read_text(encoding="utf-8")
        metadata, body = _parse_frontmatter(text)
        content_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
        policy_id = str(metadata["policy_id"])
        document = PolicyDocument(
            policy_id=policy_id,
            title=str(metadata["title"]),
            source_type=str(metadata["source_type"]),
            source_url=_first_source_url(metadata.get("source_url")),
            source_note=_optional_str(metadata.get("source_note")),
            source_path=str(markdown_path.as_posix()),
            version=str(metadata["version"]),
            effective_date=_optional_str(metadata.get("effective_date")),
            accessed_at=_optional_str(metadata.get("accessed_at")),
            content_hash=content_hash,
            metadata=metadata,
        )
        self.repository.save_policy_document(document)
        chunk_records = []
        for section, section_text in _section_chunks(body):
            embedding = self.embedding_client.embed(section_text)
            chunk_records.append(
                {
                    "chunk_id": _chunk_id(policy_id, section),
                    "section": section,
                    "text": section_text,
                    "embedding_json": embedding,
                    "token_count": len(section_text.split()),
                    "metadata_json": {
                        "title": document.title,
                        "source_type": document.source_type,
                        "source_url": document.source_url,
                        "source_note": document.source_note,
                        "source_path": document.source_path,
                        "version": document.version,
                        "related_playbooks": metadata.get("related_playbooks", []),
                        "related_rules": metadata.get("related_rules", []),
                        "related_findings": metadata.get("related_findings", []),
                    },
                }
            )
        self.repository.replace_policy_chunks(policy_id=policy_id, chunks=chunk_records)
        return document


class PolicyRetriever:
    def __init__(self, *, repository: ArcBridgeRepository, embedding_client: Any):
        self.repository = repository
        self.embedding_client = embedding_client

    def build_query_from_case(
        self,
        *,
        state: CaseState,
        playbook: PlaybookConfig,
        findings: list[ValidationFinding] | None = None,
    ) -> str:
        findings = findings if findings is not None else state.validation_findings
        query_parts = [
            playbook.playbook_id,
            state.onboarding_status.value,
            state.playbook_status.value,
        ]
        for finding in findings:
            query_parts.extend(
                [
                    finding.finding_type,
                    finding.rule_id,
                    finding.recommended_action,
                    *finding.affected_documents,
                    *finding.affected_fields,
                ]
            )
        if not findings:
            query_parts.extend(["limited account opening", "financial transaction purpose evidence"])
        return " ".join(str(part) for part in query_parts if part)

    def retrieve(
        self,
        *,
        case_id: str,
        query: str,
        top_k: int = DEFAULT_TOP_K,
        score_threshold: float = DEFAULT_SCORE_THRESHOLD,
    ) -> PolicyRetrievalResult:
        chunks = self.repository.list_policy_chunks()
        embedding_model = getattr(self.embedding_client, "model", "unknown")
        if not chunks:
            result = PolicyRetrievalResult(
                case_id=case_id,
                query=query,
                top_k=top_k,
                score_threshold=score_threshold,
                retrieved_policy_refs=[],
                embedding_model=embedding_model,
            )
            self.repository.save_policy_retrieval_log(result)
            return result

        query_embedding = self.embedding_client.embed(query)
        documents = {doc.policy_id: doc for doc in self.repository.list_policy_documents()}
        scored: list[tuple[float, Any]] = []
        for chunk in chunks:
            score = cosine_similarity(query_embedding, chunk.embedding_json)
            if score >= score_threshold:
                scored.append((score, chunk))
        scored.sort(key=lambda item: item[0], reverse=True)

        refs: list[RetrievedPolicyRef] = []
        seen_sections: set[tuple[str, str]] = set()
        for score, chunk in scored:
            key = (chunk.policy_id, chunk.section)
            if key in seen_sections:
                continue
            seen_sections.add(key)
            document = documents.get(chunk.policy_id)
            metadata = chunk.metadata_json or {}
            refs.append(
                RetrievedPolicyRef(
                    chunk_id=chunk.chunk_id,
                    policy_id=chunk.policy_id,
                    title=(document.title if document else metadata.get("title", chunk.policy_id)),
                    section=chunk.section,
                    quote=_quote(chunk.text),
                    relevance_score=score,
                    source_type=(document.source_type if document else metadata.get("source_type", "unknown")),
                    source_url=(document.source_url if document else metadata.get("source_url")),
                    source_path=(document.source_path if document else metadata.get("source_path")),
                    version=(document.version if document else metadata.get("version", "unknown")),
                )
            )
            if len(refs) >= top_k:
                break

        result = PolicyRetrievalResult(
            case_id=case_id,
            query=query,
            top_k=top_k,
            score_threshold=score_threshold,
            retrieved_policy_refs=refs,
            embedding_model=embedding_model,
        )
        self.repository.save_policy_retrieval_log(result)
        return result


class PolicyAssessmentService:
    def __init__(self, *, reasoning_client: Any, repository: ArcBridgeRepository | None = None):
        self.reasoning_client = reasoning_client
        self.repository = repository

    def create_assessment(
        self,
        *,
        state: CaseState,
        playbook: PlaybookConfig,
        findings: list[Any],
        policy_refs: list[RetrievedPolicyRef],
    ) -> PolicyGroundedAssessment:
        if not policy_refs:
            assessment = PolicyGroundedAssessment(
                case_id=state.case_id,
                playbook_id=playbook.playbook_id,
                prompt_version=PROMPT_VERSION,
                model="policy-rag-v1",
                confidence=0.0,
                rationale="No policy refs were retrieved, so no policy-grounded conclusion was generated.",
                source_refs=[],
                related_finding_ids=[finding.finding_id for finding in findings],
                retrieved_policy_refs=[],
                summary="No retrieved policy evidence is available for this review packet.",
                officer_checkpoints=[
                    "Review the rule findings without policy corpus evidence.",
                    "Request additional evidence when the submitted documents are insufficient.",
                ],
                limitations=["No policy refs were retrieved for this case."],
            )
        else:
            if not hasattr(self.reasoning_client, "generate_policy_grounded_assessment"):
                raise RuntimeError("Policy-grounded LLM assessment method is required.")
            assessment = self.reasoning_client.generate_policy_grounded_assessment(
                case_id=state.case_id,
                playbook=playbook,
                findings=findings,
                policy_refs=policy_refs,
            )
            assessment = PolicyGroundedAssessment.model_validate(assessment)
            if assessment.prohibited_decision_claims:
                limitations = [
                    *assessment.limitations,
                    "Removed prohibited final-decision wording from the policy assessment summary.",
                ]
                assessment = assessment.model_copy(
                    update={
                        "summary": "Retrieved policy evidence should be reviewed by a bank officer.",
                        "limitations": limitations,
                    }
                )
        if self.repository is not None:
            self.repository.save_policy_assessment(assessment)
        return assessment


class TransactionPolicyRagService:
    def __init__(
        self,
        *,
        repository: ArcBridgeRepository | None,
        embedding_client: Any,
        reasoning_client: Any,
    ):
        self.repository = repository
        self.embedding_client = embedding_client
        self.reasoning_client = reasoning_client

    def build_query_from_transaction_exception(
        self,
        *,
        state: CaseState,
        playbook: PlaybookConfig,
        event: TransactionEvent,
        exception_result: TransactionExceptionResult,
    ) -> str:
        query_parts: list[str] = [
            playbook.playbook_id,
            state.onboarding_status.value,
            "settlement_mode",
            "transaction_exception",
            "limited account",
            "policy",
            _enum_value(event.event_type),
            event.purpose_id or "",
            event.purpose or "",
            _enum_value(event.sandbox_result),
            _enum_value(exception_result.default_route),
            *(event.sandbox_reason_codes or []),
            *(exception_result.risk_signals or []),
            *(exception_result.recommended_actions or []),
            *[_enum_value(document_type) for document_type in event.evidence_document_types],
        ]
        purpose_config = playbook.transaction_purposes.get(event.purpose_id or "")
        if purpose_config is not None:
            query_parts.extend(
                _enum_value(document_type) for document_type in purpose_config.required_evidence
            )
        route_value = _enum_value(exception_result.default_route)
        is_reviewed_transfer = (
            _enum_value(event.event_type) == "TRANSFER"
            and route_value in {"officer_review_required", "manual_review_required"}
        )
        if _enum_value(event.sandbox_result) == "PENDING_REVIEW" or is_reviewed_transfer:
            query_parts.extend(
                [
                    "PENDING_REVIEW",
                    "pending review",
                    "pre authorization",
                    "transfer blocked before execution",
                    "balance hold",
                    "officer review",
                ]
            )
        if event.limit and event.amount > event.limit:
            query_parts.extend(["LIMIT_EXCEEDED", "amount_within_limit", "limit exceeded"])
        if _has_mismatch(event.payee_name, event.expected_payee_name):
            query_parts.extend(["PAYEE_MISMATCH", "payee_match", "recipient verification"])
        if _has_mismatch(event.payer_name, event.expected_payer_name):
            query_parts.extend(["SALARY_PAYER_MISMATCH", "salary_payer_match", "employer payroll"])
        for finding in exception_result.findings:
            query_parts.extend(
                [
                    finding.finding_type,
                    finding.rule_id,
                    finding.recommended_action,
                    _enum_value(finding.default_route),
                ]
            )
        return " ".join(str(part) for part in query_parts if part)

    def retrieve_transaction_policy_context(
        self,
        *,
        state: CaseState,
        playbook: PlaybookConfig,
        event: TransactionEvent,
        exception_result: TransactionExceptionResult,
        top_k: int = DEFAULT_TOP_K,
        score_threshold: float = DEFAULT_SCORE_THRESHOLD,
    ) -> PolicyRetrievalResult:
        query = self.build_query_from_transaction_exception(
            state=state,
            playbook=playbook,
            event=event,
            exception_result=exception_result,
        )
        if self.repository is None:
            return PolicyRetrievalResult(
                case_id=state.case_id,
                query=query,
                top_k=top_k,
                score_threshold=score_threshold,
                retrieved_policy_refs=[],
                embedding_model=getattr(self.embedding_client, "model", "unknown"),
            )
        return PolicyRetriever(
            repository=self.repository,
            embedding_client=self.embedding_client,
        ).retrieve(
            case_id=state.case_id,
            query=query,
            top_k=top_k,
            score_threshold=score_threshold,
        )

    def create_transaction_exception_assessment(
        self,
        *,
        state: CaseState,
        playbook: PlaybookConfig,
        event: TransactionEvent,
        exception_result: TransactionExceptionResult,
        policy_refs: list[RetrievedPolicyRef] | None = None,
    ) -> PolicyGroundedAssessment:
        refs = policy_refs
        if refs is None:
            refs = self.retrieve_transaction_policy_context(
                state=state,
                playbook=playbook,
                event=event,
                exception_result=exception_result,
            ).retrieved_policy_refs
        assessment = PolicyAssessmentService(reasoning_client=self.reasoning_client).create_assessment(
            state=state,
            playbook=playbook,
            findings=exception_result.findings,
            policy_refs=refs,
        )
        assessment = assessment.model_copy(
            update={
                "assessment_context": "transaction_exception",
                "transaction_id": exception_result.transaction_id,
                "event_id": exception_result.event_id or event.event_id,
                "purpose_id": exception_result.purpose_id or event.purpose_id,
                "related_finding_ids": [
                    finding.finding_id for finding in exception_result.findings
                ],
            }
        )
        if self.repository is not None:
            self.repository.save_policy_assessment(assessment)
        return assessment


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or not right or len(left) != len(right):
        return 0.0
    dot = sum(a * b for a, b in zip(left, right, strict=True))
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    score = dot / (left_norm * right_norm)
    if abs(score - 1.0) < 1e-12:
        return 1.0
    return score


def _parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    match = re.match(r"\A---\s*\n(.*?)\n---\s*\n?(.*)\Z", text, flags=re.DOTALL)
    if not match:
        raise ValueError("policy markdown must start with YAML frontmatter")
    metadata = yaml.safe_load(match.group(1)) or {}
    return metadata, match.group(2)


def _section_chunks(body: str) -> list[tuple[str, str]]:
    matches = list(re.finditer(r"^##\s+(Section[^\n]+)", body, flags=re.MULTILINE))
    if not matches:
        compact = body.strip()
        return [("Document", compact)] if compact else []
    chunks: list[tuple[str, str]] = []
    for index, match in enumerate(matches):
        start = match.start()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
        section = match.group(1).strip()
        text = body[start:end].strip()
        if text:
            chunks.append((section, text))
    return chunks


def _chunk_id(policy_id: str, section: str) -> str:
    digest = hashlib.sha1(f"{policy_id}:{section}".encode("utf-8")).hexdigest()[:12]
    return f"policy-chunk-{digest}"


def _first_source_url(value: Any) -> str | None:
    if isinstance(value, list):
        return str(value[0]) if value else None
    if value is None:
        return None
    return str(value)


def _optional_str(value: Any) -> str | None:
    return None if value is None else str(value)


def _quote(text: str, max_length: int = 500) -> str:
    compact = " ".join(text.split())
    if len(compact) <= max_length:
        return compact
    return f"{compact[: max_length - 3]}..."


def _embedding_model_from_env() -> str | None:
    import os

    value = os.getenv("OPENAI_EMBEDDING_MODEL")
    return value.strip() if value and value.strip() else None


def _enum_value(value: Any) -> str:
    return str(getattr(value, "value", value))


def _has_mismatch(left: str | None, right: str | None) -> bool:
    return bool(left and right and left.strip().lower() != right.strip().lower())
