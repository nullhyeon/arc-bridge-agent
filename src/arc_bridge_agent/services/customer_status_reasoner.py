from __future__ import annotations

import json
import re

from openai import OpenAI

from arc_bridge_agent.config import AppConfig
from arc_bridge_agent.customer_chat import JsonValue


OPENAI_TIMEOUT_SECONDS = 45.0
OPENAI_MAX_RETRIES = 3


class OpenAICustomerStatusReasoner:
    def __init__(self, config: AppConfig):
        self.config = config
        self.client = OpenAI(
            api_key=config.openai_api_key,
            timeout=OPENAI_TIMEOUT_SECONDS,
            max_retries=OPENAI_MAX_RETRIES,
        )

    def generate_customer_status_answer(
        self,
        *,
        case_id: str,
        question: str,
        context: dict[str, JsonValue],
        retrieved_refs: list[dict[str, str]],
    ) -> dict[str, JsonValue]:
        prompt = "\n".join(
            [
                "You write Korean customer-facing status explanations for a bank onboarding demo.",
                "Use only the provided case context and customer-safe references.",
                "Rules:",
                "- Explain the current status and why review/waiting is happening.",
                "- Mention what the customer can prepare.",
                "- Do not predict approval or rejection.",
                "- Do not say a transfer can execute, an account will open, or a decision is final.",
                "- Do not expose internal policy text or officer-only jargon.",
                "- Use recent_conversation in the context to answer follow-up questions consistently.",
                "Return strict JSON with keys:",
                "answer, rationale, confidence, sources, suggested_actions.",
                f"Case id: {case_id}",
                f"Question: {question}",
                f"Context: {json.dumps(context, ensure_ascii=False)}",
                f"Customer-safe references: {json.dumps(retrieved_refs, ensure_ascii=False)}",
            ]
        )
        text = self._generate_text(prompt)
        return _parse_json_object(text)

    def _generate_text(self, prompt: str) -> str:
        response = self.client.responses.create(
            model=self.config.openai_model,
            input=prompt,
        )
        output_text = getattr(response, "output_text", None)
        if output_text:
            return str(output_text)
        chunks: list[str] = []
        for item in getattr(response, "output", []) or []:
            for content in getattr(item, "content", []) or []:
                text = getattr(content, "text", None)
                if text:
                    chunks.append(str(text))
        return "\n".join(chunks)


def _parse_json_object(text: str) -> dict[str, JsonValue]:
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if match is None:
            raise
        parsed = json.loads(match.group(0))
    if isinstance(parsed, dict):
        return parsed
    raise ValueError("customer_status_answer_must_be_json_object")
