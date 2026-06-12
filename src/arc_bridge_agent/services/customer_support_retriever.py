from __future__ import annotations

from dataclasses import dataclass

from arc_bridge_agent.customer_chat import CustomerSafeReference, CustomerStatusContext


@dataclass(frozen=True, slots=True)
class CustomerSupportEntry:
    source_id: str
    title: str
    keywords: tuple[str, ...]
    summary: str


CUSTOMER_SUPPORT_ENTRIES = (
    CustomerSupportEntry(
        source_id="customer_faq.onboarding_review",
        title="온보딩 심사 대기",
        keywords=("onboarding_officer_decision", "온보딩", "심사", "대기", "거주", "서류"),
        summary="제출 서류 중 담당자 확인이 필요한 항목이 있으면 제한계좌 발급 전 검토 대기 상태가 됩니다.",
    ),
    CustomerSupportEntry(
        source_id="customer_faq.transfer_review",
        title="송금 사전심사 대기",
        keywords=("transaction_exception_review", "송금", "보류", "보증금", "한도", "임대인"),
        summary="제한계좌 기준을 벗어난 송금은 실행 전에 담당자가 증빙과 수취인 정보를 확인합니다.",
    ),
    CustomerSupportEntry(
        source_id="customer_faq.arc_conversion",
        title="일반계좌 전환 심사",
        keywords=("arc_conversion_decision", "ARC", "외국인등록증", "전환", "일반계좌"),
        summary="ARC 등록 후 기존 고객정보와 동일성 확인이 필요하면 일반계좌 전환 전 검토 상태가 됩니다.",
    ),
    CustomerSupportEntry(
        source_id="customer_faq.document_status",
        title="제출 문서 상태",
        keywords=("문서", "업로드", "파싱", "서류", "증빙", "준비"),
        summary="업로드된 문서는 파싱 후 심사에 사용되며, 부족하거나 확인이 필요한 서류는 담당자 검토 사유가 됩니다.",
    ),
)


class CustomerSupportRetriever:
    def retrieve(
        self,
        *,
        question: str,
        context: CustomerStatusContext,
        limit: int = 3,
    ) -> list[CustomerSafeReference]:
        query_terms = _query_terms(question, context)
        scored = [
            (entry, _score(entry, query_terms))
            for entry in CUSTOMER_SUPPORT_ENTRIES
        ]
        scored.sort(key=lambda item: item[1], reverse=True)
        return [
            CustomerSafeReference(
                source_id=entry.source_id,
                title=entry.title,
                summary=entry.summary,
            )
            for entry, score in scored
            if score > 0
        ][:limit]


def _query_terms(question: str, context: CustomerStatusContext) -> set[str]:
    terms = set(question.lower().split())
    status = context.current_status
    if status.gate_type:
        terms.add(status.gate_type)
    terms.add(status.onboarding_status.lower())
    return terms


def _score(entry: CustomerSupportEntry, query_terms: set[str]) -> int:
    keywords = {keyword.lower() for keyword in entry.keywords}
    return len(keywords.intersection(query_terms))
