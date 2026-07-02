from __future__ import annotations

import json
import re
from typing import Any

from openai import OpenAI

from arc_bridge_agent.config import AppConfig
from arc_bridge_agent.schemas import (
    DocumentFieldExtractionDraft,
    DocumentType,
    EvidenceComparisonDraft,
    ExtractedField,
    IntentClassification,
    LLMOutputBase,
    OfficerReviewSummaryDraft,
    PlaybookConfig,
    PolicyGroundedAssessment,
    RecoveryActionDraft,
    RetrievedPolicyRef,
    SupplementRequestDraft,
    ValidationFinding,
)

PROMPT_VERSION = "1.0.0"
OPENAI_TIMEOUT_SECONDS = 45.0
OPENAI_MAX_RETRIES = 3


class LLMOutputFormatError(RuntimeError):
    """The model kept returning output that is not a JSON object."""


class EvidenceReasoningClient:
    """OpenAI-backed reasoning and communication layer.

    It may interpret evidence and draft communication, but it must not make
    final financial decisions.
    """

    def __init__(self, config: AppConfig):
        self.config = config
        self.client = OpenAI(
            api_key=config.openai_api_key,
            timeout=OPENAI_TIMEOUT_SECONDS,
            max_retries=OPENAI_MAX_RETRIES,
        )

    def classify_transaction_intent(
        self,
        *,
        text: str,
        playbook: PlaybookConfig,
        case_id: str = "case-unknown",
    ) -> IntentClassification:
        prompt = f"""
You are an evidence reasoning layer for a Pre-ARC financial onboarding agent.
Classify the user's natural-language transaction purpose into exactly one of:
{", ".join(playbook.primary_transaction_purposes)}.

Return strict JSON with keys: intent, confidence, rationale.
Do not approve, reject, block, or make a final financial decision.

User text:
{text}
"""
        data = self._generate_json(prompt)
        intent = str(data.get("intent", "")).strip()
        if intent not in playbook.primary_transaction_purposes:
            intent = playbook.primary_transaction_purposes[0]
        confidence = _confidence_from_llm(data.get("confidence", 0.5))
        return _guarded_output(
            IntentClassification(
                case_id=case_id,
                prompt_version=PROMPT_VERSION,
                model=self.config.openai_model,
                intent=intent,
                confidence=confidence,
                rationale=str(data.get("rationale", "classified from user text")),
                source_refs=["user_text"],
            ),
            safe_updates={
                "rationale": "Intent classified for rule evaluation without a final financial decision."
            },
        )

    def draft_document_fields(
        self,
        *,
        case_id: str,
        document_id: str,
        document_type: DocumentType,
        raw_text: str,
    ) -> DocumentFieldExtractionDraft:
        prompt = f"""
Extract candidate fields from this document text.
Return strict JSON with keys: confidence, rationale, source_refs, field_candidates.
Each field candidate must include field_name, value, confidence, evidence_ref.

Document type: {document_type.value}
Document id: {document_id}
Text:
{raw_text}
"""
        data = self._generate_json(prompt)
        field_candidates = [
            ExtractedField(
                document_id=document_id,
                document_type=document_type,
                field_name=str(item.get("field_name", "")),
                value=str(item.get("value", "")),
                confidence=_confidence_from_llm(item.get("confidence", 0.5)),
                evidence_ref=str(item.get("evidence_ref", f"{document_id}:{item.get('field_name', 'field')}")),
            )
            for item in data.get("field_candidates", [])
            if item.get("field_name") and item.get("value")
        ]
        return _guarded_output(
            DocumentFieldExtractionDraft(
                case_id=case_id,
                prompt_version=PROMPT_VERSION,
                model=self.config.openai_model,
                confidence=_confidence_from_llm(data.get("confidence", 0.5)),
                rationale=str(data.get("rationale", "field candidates extracted from text")),
                source_refs=_string_refs_from_llm(data.get("source_refs", [document_id])),
                document_id=document_id,
                document_type=document_type,
                field_candidates=field_candidates,
            ),
            safe_updates={"rationale": "Field candidates extracted for rule validation."},
        )

    def compare_evidence(
        self,
        *,
        case_id: str,
        comparison_type: str,
        values: dict[str, str],
    ) -> EvidenceComparisonDraft:
        prompt = f"""
Compare evidence values for a bank officer review workflow.
Return strict JSON with keys: explanation, matched, requires_officer_review, confidence, rationale, source_refs.
Do not approve, reject, block, or make a final financial decision.

Comparison type: {comparison_type}
Values: {json.dumps(values, ensure_ascii=False)}
"""
        data = self._generate_json(prompt)
        return _guarded_output(
            EvidenceComparisonDraft(
                case_id=case_id,
                prompt_version=PROMPT_VERSION,
                model=self.config.openai_model,
                confidence=_confidence_from_llm(data.get("confidence", 0.5)),
                rationale=str(data.get("rationale", "evidence values compared")),
                source_refs=_string_refs_from_llm(data.get("source_refs", list(values))),
                comparison_type=comparison_type,
                explanation=str(data.get("explanation", "")),
                matched=bool(data.get("matched", False)),
                requires_officer_review=bool(data.get("requires_officer_review", True)),
            ),
            safe_updates={
                "explanation": "Evidence differences require bank officer review.",
                "rationale": "Evidence comparison prepared without a final financial decision.",
            },
        )

    def generate_supplement_request(
        self,
        *,
        case_id: str = "case-unknown",
        findings: list[ValidationFinding],
        playbook: PlaybookConfig,
        customer_language: str = "English",
    ) -> SupplementRequestDraft:
        findings_payload = [finding.model_dump(mode="json") for finding in findings]
        prompt = f"""
You write guarded customer-facing supplement requests for a bank review workflow.
Language: {customer_language}
Playbook: {playbook.playbook_id} version {playbook.version}

Findings:
{json.dumps(findings_payload, ensure_ascii=False)}

Rules:
- Ask only for documents or explanations connected to the findings.
- Never say the account is approved, rejected, safe, risky, or blocked.
- Make clear that a bank officer will review the information.
- Keep it concise.

Return strict JSON with keys: message, requested_documents, related_findings, confidence, rationale, source_refs.
"""
        data = self._generate_json(prompt)
        return _guarded_output(
            SupplementRequestDraft(
                case_id=case_id,
                prompt_version=PROMPT_VERSION,
                model=self.config.openai_model,
                confidence=_confidence_from_llm(data.get("confidence", 0.5)),
                rationale=str(data.get("rationale", "supplement request generated from findings")),
                source_refs=_string_refs_from_llm(
                    data.get("source_refs", [finding.finding_id for finding in findings])
                ),
                message=str(data.get("message", "")),
                requested_documents=_document_types_from_llm(data.get("requested_documents", [])),
                related_findings=_string_refs_from_llm(
                    data.get("related_findings", [finding.finding_id for finding in findings])
                ),
            ),
            safe_updates={
                "message": "Additional information is required for bank officer review.",
                "rationale": "Guarded supplement request generated from rule findings.",
            },
        )

    def generate_officer_summary(
        self,
        *,
        case_id: str = "case-unknown",
        findings: list[ValidationFinding],
        playbook: PlaybookConfig,
    ) -> OfficerReviewSummaryDraft:
        prompt = f"""
Summarize a Pre-ARC onboarding review packet for a bank officer.
Playbook: {playbook.playbook_id} version {playbook.version}
Findings: {json.dumps([f.model_dump(mode="json") for f in findings], ensure_ascii=False)}

Mention evidence gaps, officer checkpoints, and uncertainty. Do not approve or reject.
Return strict JSON with keys: summary, officer_checkpoints, finding_ids, confidence, rationale, source_refs.
"""
        data = self._generate_json(prompt)
        return _guarded_output(
            OfficerReviewSummaryDraft(
                case_id=case_id,
                prompt_version=PROMPT_VERSION,
                model=self.config.openai_model,
                confidence=_confidence_from_llm(data.get("confidence", 0.5)),
                rationale=str(data.get("rationale", "officer summary generated from findings")),
                source_refs=_string_refs_from_llm(
                    data.get("source_refs", [finding.finding_id for finding in findings])
                ),
                summary=str(data.get("summary", "")),
                officer_checkpoints=_string_refs_from_llm(
                    data.get("officer_checkpoints", playbook.officer_checkpoints)
                ),
                finding_ids=_string_refs_from_llm(
                    data.get("finding_ids", [finding.finding_id for finding in findings])
                ),
            ),
            safe_updates={
                "summary": "Rule findings and evidence should be reviewed by a bank officer.",
                "rationale": "Guarded officer summary generated from rule findings.",
            },
        )

    def generate_policy_grounded_assessment(
        self,
        *,
        case_id: str,
        playbook: PlaybookConfig,
        findings: list[ValidationFinding],
        policy_refs: list[RetrievedPolicyRef],
    ) -> PolicyGroundedAssessment:
        prompt = f"""
Create a policy-grounded assessment for a bank officer review packet.
Use only the retrieved_policy_refs as policy evidence.
Do not approve, reject, block, allow, label as safe, or make a final financial decision.

Playbook: {playbook.playbook_id} version {playbook.version}
Findings: {json.dumps([finding.model_dump(mode="json") for finding in findings], ensure_ascii=False)}
Retrieved policy refs: {json.dumps([ref.model_dump(mode="json") for ref in policy_refs], ensure_ascii=False)}

Return strict JSON with keys:
summary, officer_checkpoints, limitations, related_finding_ids, policy_ref_ids,
confidence, rationale, source_refs.
"""
        data = self._generate_json(prompt)
        policy_ref_ids = _string_refs_from_llm(data.get("policy_ref_ids", []))
        source_refs = _string_refs_from_llm(data.get("source_refs", policy_ref_ids))
        return _guarded_output(
            PolicyGroundedAssessment(
                case_id=case_id,
                playbook_id=playbook.playbook_id,
                prompt_version=PROMPT_VERSION,
                model=self.config.openai_model,
                confidence=_confidence_from_llm(data.get("confidence", 0.5)),
                rationale=str(data.get("rationale", "policy-grounded assessment generated from retrieved refs")),
                source_refs=source_refs or [ref.chunk_id for ref in policy_refs],
                related_finding_ids=_string_refs_from_llm(
                    data.get("related_finding_ids", [finding.finding_id for finding in findings])
                ),
                retrieved_policy_refs=policy_refs,
                summary=str(data.get("summary", "")),
                officer_checkpoints=_string_refs_from_llm(data.get("officer_checkpoints", [])),
                limitations=_string_refs_from_llm(data.get("limitations", [])),
            ),
            safe_updates={
                "summary": "Retrieved policy evidence should be reviewed by a bank officer.",
                "rationale": "Guarded policy assessment generated without a final financial decision.",
            },
        )

    def generate_recovery_explanation(
        self,
        *,
        case_id: str = "case-unknown",
        risk_signals: list[str],
        actions: list[str],
        playbook: PlaybookConfig,
    ) -> RecoveryActionDraft:
        allowed_actions = [action for action in actions if action in playbook.allowed_action_set]
        prompt = f"""
Explain a limited-account transaction exception for a Pre-ARC customer.
Risk signals: {risk_signals}
Allowed next actions: {allowed_actions}

Rules:
- Explain the situation without making a final financial decision.
- Use only the allowed next actions.
- Say officer review is needed when officer_review is included.
Return strict JSON with keys: explanation, actions, risk_signals, confidence, rationale, source_refs.
"""
        data = self._generate_json(prompt)
        returned_actions = [
            action
            for action in _string_refs_from_llm(data.get("actions", allowed_actions))
            if action in allowed_actions
        ]
        return _guarded_output(
            RecoveryActionDraft(
                case_id=case_id,
                prompt_version=PROMPT_VERSION,
                model=self.config.openai_model,
                confidence=_confidence_from_llm(data.get("confidence", 0.5)),
                rationale=str(data.get("rationale", "recovery explanation generated from rule result")),
                source_refs=_string_refs_from_llm(data.get("source_refs", [])),
                explanation=str(data.get("explanation", "")),
                actions=_string_refs_from_llm(returned_actions),
                risk_signals=_string_refs_from_llm(data.get("risk_signals", risk_signals)),
            ),
            safe_updates={
                "explanation": "Additional review is required for this transaction exception.",
                "rationale": "Guarded recovery explanation generated from rule results.",
            },
        )

    def _generate_text(self, prompt: str) -> str:
        response = self.client.responses.create(
            model=self.config.openai_model,
            input=prompt,
        )
        output_text = getattr(response, "output_text", None)
        if output_text:
            return output_text
        chunks: list[str] = []
        for item in getattr(response, "output", []) or []:
            for content in getattr(item, "content", []) or []:
                text = getattr(content, "text", None)
                if text:
                    chunks.append(text)
        return "\n".join(chunks)

    def _generate_json(self, prompt: str) -> dict[str, Any]:
        text = self._generate_text(prompt)
        parsed = _try_parse_json_object(text)
        if parsed is not None:
            return parsed
        # One corrective round-trip: transient formatting slips are common
        # and should not fail the whole workflow run.
        retry_text = self._generate_text(
            prompt + "\n\nReturn ONLY a valid JSON object with no surrounding text."
        )
        parsed = _try_parse_json_object(retry_text)
        if parsed is not None:
            return parsed
        raise LLMOutputFormatError("llm_output_not_a_json_object")


def _try_parse_json_object(text: str) -> dict[str, Any] | None:
    candidates = [text]
    match = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if match:
        candidates.append(match.group(0))
    for candidate in candidates:
        try:
            parsed = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            return parsed
    return None


def _document_types_from_llm(values: Any) -> list[DocumentType]:
    normalized: list[DocumentType] = []
    for value in values or []:
        candidate = _document_type_value(value)
        if candidate is None:
            continue
        try:
            normalized.append(DocumentType(candidate))
        except ValueError:
            continue
    return list(dict.fromkeys(normalized))


def _document_type_value(value: Any) -> str | None:
    if isinstance(value, DocumentType):
        return value.value
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        for key in ("document_type", "type", "id", "value"):
            candidate = value.get(key)
            if isinstance(candidate, str):
                return candidate
        document_name = value.get("document_name") or value.get("name")
        if isinstance(document_name, str):
            normalized_name = document_name.strip().lower().replace(" ", "_")
            if normalized_name.endswith("_document"):
                normalized_name = normalized_name[: -len("_document")]
            return normalized_name
    return None


def _guarded_output(output: LLMOutputBase, *, safe_updates: dict[str, Any]):
    if output.prohibited_decision_claims:
        return output.model_copy(update=safe_updates)
    return output


def _confidence_from_llm(value: Any) -> float:
    if isinstance(value, str):
        normalized = value.strip().lower()
        labels = {
            "very low": 0.1,
            "low": 0.3,
            "medium": 0.5,
            "moderate": 0.5,
            "high": 0.8,
            "very high": 0.95,
        }
        if normalized in labels:
            return labels[normalized]
        try:
            value = float(normalized)
        except ValueError:
            return 0.5
    try:
        confidence = float(value)
    except (TypeError, ValueError):
        return 0.5
    return min(max(confidence, 0.0), 1.0)


def _string_refs_from_llm(values: Any) -> list[str]:
    if values is None:
        return []
    if isinstance(values, str):
        return [values]
    refs: list[str] = []
    for value in values:
        ref = _string_ref_value(value)
        if ref:
            refs.append(ref)
    return list(dict.fromkeys(refs))


def _string_ref_value(value: Any) -> str | None:
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        for key in (
            "finding_id",
            "document_id",
            "event_id",
            "packet_id",
            "rule_id",
            "id",
            "value",
            "name",
            "checkpoint",
            "action",
        ):
            candidate = value.get(key)
            if isinstance(candidate, str):
                return candidate
    return None
