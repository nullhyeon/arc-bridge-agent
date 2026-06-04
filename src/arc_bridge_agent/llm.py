from __future__ import annotations

import json
import re
from typing import Any

from openai import OpenAI

from arc_bridge_agent.config import AppConfig
from arc_bridge_agent.schemas import IntentClassification, PlaybookConfig, ValidationFinding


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
            intent=intent,
            confidence=confidence,
            rationale=str(data.get("rationale", "classified from user text")),
        )

    def generate_supplement_request(
        self,
        *,
        findings: list[ValidationFinding],
        playbook: PlaybookConfig,
        customer_language: str = "English",
    ) -> str:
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

Return only the message text.
"""
        return self._generate_text(prompt).strip()

    def generate_officer_summary(
        self,
        *,
        findings: list[ValidationFinding],
        playbook: PlaybookConfig,
    ) -> str:
        prompt = f"""
Summarize a Pre-ARC onboarding review packet for a bank officer.
Playbook: {playbook.playbook_id} version {playbook.version}
Findings: {json.dumps([f.model_dump(mode="json") for f in findings], ensure_ascii=False)}

Mention evidence gaps, officer checkpoints, and uncertainty. Do not approve or reject.
Return a concise paragraph.
"""
        return self._generate_text(prompt).strip()

    def generate_recovery_explanation(
        self,
        *,
        risk_signals: list[str],
        actions: list[str],
        playbook: PlaybookConfig,
    ) -> str:
        allowed_actions = [action for action in actions if action in playbook.allowed_action_set]
        prompt = f"""
Explain a limited-account transaction exception for a Pre-ARC customer.
Risk signals: {risk_signals}
Allowed next actions: {allowed_actions}

Rules:
- Explain the situation without making a final financial decision.
- Use only the allowed next actions.
- Say officer review is needed when officer_review is included.
Return a concise explanation.
"""
        return self._generate_text(prompt).strip()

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

