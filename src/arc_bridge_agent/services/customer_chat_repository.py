from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from arc_bridge_agent.customer_chat import CustomerChatResponse, CustomerChatStatus
from arc_bridge_agent.persistence.models import (
    BankingTransactionRecord,
    CustomerChatMessageRecord,
)


class CustomerChatRepository:
    def __init__(self, session_factory: sessionmaker[Session]):
        self.session_factory = session_factory

    def save_message(self, response: CustomerChatResponse) -> CustomerChatResponse:
        with self.session_factory() as session:
            created_at = response.created_at or datetime.utcnow()
            record = CustomerChatMessageRecord(
                message_id=response.message_id,
                case_id=response.case_id,
                question_text=response.question,
                answer_text=response.answer,
                current_status_json=response.current_status.model_dump(mode="json"),
                sources_json=response.sources,
                suggested_actions_json=response.suggested_actions,
                prohibited_decision_claims_json=response.prohibited_decision_claims,
                created_at=created_at,
            )
            session.add(record)
            session.commit()
        return response.model_copy(update={"created_at": created_at})

    def list_messages(self, case_id: str) -> list[CustomerChatResponse]:
        with self.session_factory() as session:
            rows = session.execute(
                select(CustomerChatMessageRecord)
                .where(CustomerChatMessageRecord.case_id == case_id)
                .order_by(CustomerChatMessageRecord.created_at, CustomerChatMessageRecord.message_id)
            ).scalars()
            return [self._message_response(row) for row in rows]

    def recent_messages(self, case_id: str, *, limit: int) -> list[CustomerChatResponse]:
        with self.session_factory() as session:
            rows = session.execute(
                select(CustomerChatMessageRecord)
                .where(CustomerChatMessageRecord.case_id == case_id)
                .order_by(
                    CustomerChatMessageRecord.created_at.desc(),
                    CustomerChatMessageRecord.message_id.desc(),
                )
                .limit(limit)
            ).scalars()
            return [self._message_response(row) for row in reversed(list(rows))]

    def latest_banking_transaction(self, case_id: str) -> BankingTransactionRecord | None:
        with self.session_factory() as session:
            return session.execute(
                select(BankingTransactionRecord)
                .where(BankingTransactionRecord.case_id == case_id)
                .order_by(
                    BankingTransactionRecord.created_at.desc(),
                    BankingTransactionRecord.transaction_id.desc(),
                )
                .limit(1)
            ).scalar_one_or_none()

    def _message_response(self, record: CustomerChatMessageRecord) -> CustomerChatResponse:
        return CustomerChatResponse(
            message_id=record.message_id,
            case_id=record.case_id,
            question=record.question_text,
            answer=record.answer_text,
            current_status=CustomerChatStatus.model_validate(record.current_status_json),
            sources=list(record.sources_json or []),
            suggested_actions=list(record.suggested_actions_json or []),
            prohibited_decision_claims=list(record.prohibited_decision_claims_json or []),
            created_at=record.created_at,
        )
