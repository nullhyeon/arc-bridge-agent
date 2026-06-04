from __future__ import annotations

from typing import Any

from arc_bridge_agent.schemas import (
    CaseState,
    ConversionDecision,
    ConversionDecisionRecord,
    DocumentType,
    ExceptionDecision,
    ExceptionReviewDecision,
    OfficerDecision,
    OfficerDecisionRecord,
    PlaybookStatus,
    RouteKey,
)


def validation_route(state: CaseState) -> RouteKey:
    if any(finding.requires_manual_review for finding in state.validation_findings):
        return RouteKey.MANUAL_REVIEW_REQUIRED
    if any(finding.finding_type == "MISSING_REQUIRED_DOCUMENT" for finding in state.validation_findings):
        return RouteKey.SUPPLEMENT_REQUIRED
    if any(finding.requires_officer_review for finding in state.validation_findings):
        return RouteKey.OFFICER_REVIEW_REQUIRED
    return RouteKey.REVIEW_READY


def playbook_status_for_findings(findings: list[Any]) -> PlaybookStatus:
    if not findings:
        return PlaybookStatus.VERIFIED
    if any(finding.requires_manual_review for finding in findings):
        return PlaybookStatus.MANUAL_REVIEW_REQUIRED
    if any(finding.finding_type == "MISSING_REQUIRED_DOCUMENT" for finding in findings):
        return PlaybookStatus.NEEDS_SUPPLEMENT
    if any(finding.requires_officer_review for finding in findings):
        return PlaybookStatus.NEEDS_OFFICER_CONFIRMATION
    return PlaybookStatus.MISMATCHED


def missing_required_document_types(state: CaseState) -> list[DocumentType]:
    document_types: list[DocumentType] = []
    for finding in state.validation_findings:
        if finding.finding_type != "MISSING_REQUIRED_DOCUMENT":
            continue
        for affected_document in finding.affected_documents:
            document_types.append(DocumentType(affected_document))
    return list(dict.fromkeys(document_types))


def validation_route_key(payload: dict[str, Any]) -> str:
    return payload["validation_route"]


def route_for_officer_decision(decision: OfficerDecisionRecord) -> RouteKey:
    return {
        OfficerDecision.REQUEST_SUPPLEMENT: RouteKey.REQUEST_SUPPLEMENT,
        OfficerDecision.MANUAL_REVIEW: RouteKey.MANUAL_REVIEW,
        OfficerDecision.REJECTED: RouteKey.REJECTED,
        OfficerDecision.APPROVED_LIMITED_ACCOUNT: RouteKey.APPROVED_LIMITED_ACCOUNT,
    }[decision.decision_type]


def officer_route_key(payload: dict[str, Any]) -> str:
    return payload["officer_route"]


def exception_route_key(payload: dict[str, Any]) -> str:
    return payload["exception_route"]


def route_for_conversion_decision(decision: ConversionDecisionRecord) -> RouteKey:
    return {
        ConversionDecision.APPROVED_CONVERSION: RouteKey.CONVERSION_APPROVED,
        ConversionDecision.REQUEST_SUPPLEMENT: RouteKey.CONVERSION_SUPPLEMENT_REQUIRED,
        ConversionDecision.MANUAL_REVIEW: RouteKey.CONVERSION_MANUAL_REVIEW,
        ConversionDecision.REJECTED: RouteKey.CONVERSION_REJECTED,
    }[decision.decision]


def route_after_exception_decision(
    default_route: RouteKey,
    decision: ExceptionReviewDecision | None,
) -> RouteKey:
    if decision is None:
        return default_route
    return {
        ExceptionDecision.APPROVE_EXCEPTION: RouteKey.TRANSACTION_NORMAL,
        ExceptionDecision.REQUEST_SUPPLEMENT: RouteKey.USER_SUPPLEMENT_REQUIRED,
        ExceptionDecision.MANUAL_REVIEW: RouteKey.MANUAL_REVIEW_REQUIRED,
        ExceptionDecision.REJECT_TRANSACTION: RouteKey.MANUAL_REVIEW_REQUIRED,
    }[decision.decision]


def conversion_route_key(payload: dict[str, Any]) -> str:
    return payload["conversion_route"]

