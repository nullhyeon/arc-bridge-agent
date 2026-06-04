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
    OfficerReviewSummaryDraft,
    PlaybookConfig,
    RecoveryActionDraft,
    SupplementRequestDraft,
    ValidationFinding,
)

PROMPT_VERSION = "1.0.0"


class EvidenceReasoningClient:
    """OpenAI-backed reasoning and communication layer.

    It may interpret evidence and draft communication, but it must not make
    final financial decisions.
    """

    def __init__(self, config: AppConfig):
        self.config = config
        self.client = OpenAI(api_key=config.openai_api_key)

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
        confidence = float(data.get("confidence", 0.5))
        confidence = min(max(confidence, 0.0), 1.0)
        return IntentClassification(
            case_id=case_id,
            prompt_version=PROMPT_VERSION,
            model=self.config.openai_model,
            intent=intent,
            confidence=confidence,
            rationale=str(data.get("rationale", "classified from user text")),
            source_refs=["user_text"],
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
                confidence=float(item.get("confidence", 0.5)),
                evidence_ref=str(item.get("evidence_ref", f"{document_id}:{item.get('field_name', 'field')}")),
            )
            for item in data.get("field_candidates", [])
            if item.get("field_name") and item.get("value")
        ]
        return DocumentFieldExtractionDraft(
            case_id=case_id,
            prompt_version=PROMPT_VERSION,
            model=self.config.openai_model,
            confidence=float(data.get("confidence", 0.5)),
            rationale=str(data.get("rationale", "field candidates extracted from text")),
            source_refs=data.get("source_refs", [document_id]),
            document_id=document_id,
            document_type=document_type,
            field_candidates=field_candidates,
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
        return EvidenceComparisonDraft(
            case_id=case_id,
            prompt_version=PROMPT_VERSION,
            model=self.config.openai_model,
            confidence=float(data.get("confidence", 0.5)),
            rationale=str(data.get("rationale", "evidence values compared")),
            source_refs=data.get("source_refs", list(values)),
            comparison_type=comparison_type,
            explanation=str(data.get("explanation", "")),
            matched=bool(data.get("matched", False)),
            requires_officer_review=bool(data.get("requires_officer_review", True)),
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
        return SupplementRequestDraft(
            case_id=case_id,
            prompt_version=PROMPT_VERSION,
            model=self.config.openai_model,
            confidence=float(data.get("confidence", 0.5)),
            rationale=str(data.get("rationale", "supplement request generated from findings")),
            source_refs=data.get("source_refs", [finding.finding_id for finding in findings]),
            message=str(data.get("message", "")),
            requested_documents=[DocumentType(value) for value in data.get("requested_documents", [])],
            related_findings=data.get("related_findings", [finding.finding_id for finding in findings]),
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
        return OfficerReviewSummaryDraft(
            case_id=case_id,
            prompt_version=PROMPT_VERSION,
            model=self.config.openai_model,
            confidence=float(data.get("confidence", 0.5)),
            rationale=str(data.get("rationale", "officer summary generated from findings")),
            source_refs=data.get("source_refs", [finding.finding_id for finding in findings]),
            summary=str(data.get("summary", "")),
            officer_checkpoints=data.get("officer_checkpoints", playbook.officer_checkpoints),
            finding_ids=data.get("finding_ids", [finding.finding_id for finding in findings]),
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
        returned_actions = [action for action in data.get("actions", allowed_actions) if action in allowed_actions]
        return RecoveryActionDraft(
            case_id=case_id,
            prompt_version=PROMPT_VERSION,
            model=self.config.openai_model,
            confidence=float(data.get("confidence", 0.5)),
            rationale=str(data.get("rationale", "recovery explanation generated from rule result")),
            source_refs=data.get("source_refs", []),
            explanation=str(data.get("explanation", "")),
            actions=returned_actions,
            risk_signals=data.get("risk_signals", risk_signals),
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
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", text, flags=re.DOTALL)
            if not match:
                raise
            return json.loads(match.group(0))
