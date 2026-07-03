from __future__ import annotations

from datetime import datetime, timezone

from arc_bridge_agent.config import AppConfig
from arc_bridge_agent.customer_chat import (
    CustomerChatHistoryResponse,
    CustomerChatResponse,
    CustomerChatStatus,
    CustomerStatusAnswerDraft,
    CustomerStatusContext,
    CustomerStatusReasoner,
)
from arc_bridge_agent.persistence.repositories import ArcBridgeRepository
from arc_bridge_agent.services.customer_chat_repository import CustomerChatRepository
from arc_bridge_agent.services.customer_status_reasoner import OpenAICustomerStatusReasoner
from arc_bridge_agent.services.customer_support_retriever import CustomerSupportRetriever


# How many prior exchanges accompany a new question so the reasoner can
# resolve follow-ups ("what about that second item?") in context.
RECENT_CONVERSATION_LIMIT = 6


class CustomerStatusChatService:
    def __init__(
        self,
        *,
        repository: ArcBridgeRepository,
        reasoning_client: CustomerStatusReasoner | None = None,
        config: AppConfig | None = None,
        chat_repository: CustomerChatRepository | None = None,
        support_retriever: CustomerSupportRetriever | None = None,
    ):
        self.repository = repository
        self.reasoning_client = reasoning_client
        self.config = config
        self.chat_repository = chat_repository or CustomerChatRepository(repository.session_factory)
        self.support_retriever = support_retriever or CustomerSupportRetriever()

    def create_message(self, *, case_id: str, message: str) -> CustomerChatResponse:
        context = self._build_context(case_id)
        retrieved_refs = self.support_retriever.retrieve(
            question=message,
            context=context,
        )
        draft = CustomerStatusAnswerDraft.model_validate(
            self._reasoner().generate_customer_status_answer(
                case_id=case_id,
                question=message,
                context=context.model_dump(mode="json"),
                retrieved_refs=[ref.model_dump(mode="json") for ref in retrieved_refs],
            )
        )
        prohibited_claims = draft.prohibited_decision_claims
        answer = draft.answer.strip()
        suggested_actions = draft.suggested_actions
        if prohibited_claims or not answer:
            answer = self._fallback_answer(context)
            suggested_actions = self._fallback_actions(context)

        response = CustomerChatResponse(
            case_id=case_id,
            question=message,
            answer=answer,
            current_status=context.current_status,
            sources=_unique(["case_state", *draft.sources, *[ref.source_id for ref in retrieved_refs]]),
            suggested_actions=_unique(suggested_actions),
            prohibited_decision_claims=prohibited_claims,
            created_at=datetime.now(timezone.utc),
        )
        return self.chat_repository.save_message(response)

    def list_messages(self, *, case_id: str) -> CustomerChatHistoryResponse:
        self.repository.get_case_record(case_id)
        return CustomerChatHistoryResponse(
            messages=self.chat_repository.list_messages(case_id)
        )

    def _build_context(self, case_id: str) -> CustomerStatusContext:
        record = self.repository.get_case_record(case_id)
        state = self.repository.get_case_state(case_id)
        pending_gate = self.repository.pending_gate(case_id=case_id)
        latest_transaction = self.chat_repository.latest_banking_transaction(case_id)
        latest_transaction_status = latest_transaction.status if latest_transaction else None
        status = CustomerChatStatus(
            run_status=record.run_status,
            onboarding_status=record.onboarding_status,
            current_node=record.current_node,
            next_node=record.next_node,
            gate_id=pending_gate.gate_id if pending_gate else None,
            gate_type=pending_gate.gate_type if pending_gate else None,
            gate_status=pending_gate.status if pending_gate else None,
            latest_transaction_status=latest_transaction_status,
        )
        return CustomerStatusContext(
            case_id=case_id,
            playbook_id=record.playbook_id,
            applicant_name=record.applicant_name,
            current_status=status,
            submitted_documents=[document.document_type for document in self.repository.list_documents(case_id)],
            pending_gate=(
                {
                    "gate_id": pending_gate.gate_id,
                    "gate_type": pending_gate.gate_type,
                    "status": pending_gate.status,
                    "summary": pending_gate.summary,
                }
                if pending_gate
                else None
            ),
            latest_transaction=(
                {
                    "transaction_id": latest_transaction.transaction_id,
                    "transaction_type": latest_transaction.transaction_type,
                    "status": latest_transaction.status,
                    "amount": latest_transaction.amount,
                    "counterparty_name": latest_transaction.counterparty_name,
                }
                if latest_transaction
                else None
            ),
            recent_conversation=[
                {"question": exchange.question, "answer": exchange.answer}
                for exchange in self.chat_repository.recent_messages(
                    case_id, limit=RECENT_CONVERSATION_LIMIT
                )
            ],
        )

    def _reasoner(self) -> CustomerStatusReasoner:
        if (
            self.reasoning_client is not None
            and hasattr(self.reasoning_client, "generate_customer_status_answer")
        ):
            return self.reasoning_client
        config = self.config or AppConfig.from_env()
        return OpenAICustomerStatusReasoner(config)

    def _fallback_answer(self, context: CustomerStatusContext) -> str:
        match context.current_status.gate_type:
            case "onboarding_officer_decision":
                return (
                    "현재 온보딩 심사는 담당자 검토 상태입니다. 제출 서류 중 원본 또는 "
                    "유효성 확인이 필요한 항목이 있어 제한계좌 발급 전 검토가 진행 중입니다."
                )
            case "transaction_exception_review":
                return (
                    "현재 송금 요청은 실행 전 담당자 검토 상태입니다. 금액, 수취인 또는 "
                    "증빙 확인이 필요한 항목이 있어 검토 결과가 나올 때까지 송금은 대기합니다."
                )
            case "arc_conversion_decision":
                return (
                    "현재 일반계좌 전환은 담당자 검토 상태입니다. ARC 정보와 기존 고객정보의 "
                    "동일성 확인이 완료되면 다음 상태가 화면에 반영됩니다."
                )
            case _:
                return (
                    "현재 신청 상태를 확인했습니다. 화면에 표시된 단계 기준으로 다음 절차가 "
                    "진행되며, 추가 확인이 필요한 경우 담당자 검토 상태로 표시됩니다."
                )

    def _fallback_actions(self, context: CustomerStatusContext) -> list[str]:
        match context.current_status.gate_type:
            case "onboarding_officer_decision":
                return ["담당자 검토 결과를 기다려 주세요.", "거주 증빙 원본을 준비해 주세요."]
            case "transaction_exception_review":
                return ["담당자 검토 결과를 기다려 주세요.", "거래 목적 증빙을 준비해 주세요."]
            case "arc_conversion_decision":
                return ["담당자 검토 결과를 기다려 주세요.", "ARC 원본을 준비해 주세요."]
            case _:
                return ["현재 화면의 진행 상태를 확인해 주세요."]


def _unique(values: list[str]) -> list[str]:
    return list(dict.fromkeys(value for value in values if value))
