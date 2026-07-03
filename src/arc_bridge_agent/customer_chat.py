from __future__ import annotations

from datetime import datetime
from typing import Protocol
from uuid import uuid4

from pydantic import BaseModel, Field, model_validator

type JsonValue = str | int | float | bool | None | list["JsonValue"] | dict[str, "JsonValue"]


CUSTOMER_PROHIBITED_DECISION_PHRASES = [
    "approved",
    "rejected",
    "blocked",
    "account will be opened",
    "transaction is allowed",
    "승인될 것입니다",
    "거절될 것입니다",
    "송금 가능합니다",
    "계좌가 발급됩니다",
    "확정됩니다",
]


class CustomerChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)


class CustomerChatStatus(BaseModel):
    run_status: str
    onboarding_status: str
    current_node: str | None = None
    next_node: str | None = None
    gate_id: str | None = None
    gate_type: str | None = None
    gate_status: str | None = None
    latest_transaction_status: str | None = None


class CustomerSafeReference(BaseModel):
    source_id: str
    title: str
    summary: str


class CustomerStatusContext(BaseModel):
    case_id: str
    playbook_id: str
    applicant_name: str
    current_status: CustomerChatStatus
    submitted_documents: list[str] = Field(default_factory=list)
    pending_gate: dict[str, str] | None = None
    latest_transaction: dict[str, str | int | None] | None = None
    recent_conversation: list[dict[str, str]] = Field(default_factory=list)


class CustomerStatusAnswerDraft(BaseModel):
    answer: str
    rationale: str
    confidence: float = Field(ge=0, le=1)
    sources: list[str] = Field(default_factory=list)
    suggested_actions: list[str] = Field(default_factory=list)
    prohibited_decision_claims: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def record_prohibited_claims(self) -> "CustomerStatusAnswerDraft":
        text = " ".join([self.answer, self.rationale, *self.suggested_actions]).lower()
        found = [
            phrase
            for phrase in CUSTOMER_PROHIBITED_DECISION_PHRASES
            if phrase.lower() in text
        ]
        self.prohibited_decision_claims = sorted(
            set(self.prohibited_decision_claims).union(found)
        )
        return self


class CustomerChatResponse(BaseModel):
    message_id: str = Field(default_factory=lambda: f"chat-{uuid4().hex[:8]}")
    case_id: str
    question: str
    answer: str
    current_status: CustomerChatStatus
    sources: list[str] = Field(default_factory=list)
    suggested_actions: list[str] = Field(default_factory=list)
    prohibited_decision_claims: list[str] = Field(default_factory=list)
    created_at: datetime | None = None


class CustomerChatHistoryResponse(BaseModel):
    messages: list[CustomerChatResponse] = Field(default_factory=list)


class CustomerStatusReasoner(Protocol):
    def generate_customer_status_answer(
        self,
        *,
        case_id: str,
        question: str,
        context: dict[str, JsonValue],
        retrieved_refs: list[dict[str, str]],
    ) -> dict[str, JsonValue]:
        ...
