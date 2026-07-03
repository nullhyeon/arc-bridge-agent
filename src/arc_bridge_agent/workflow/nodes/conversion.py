from __future__ import annotations

from typing import Any
from uuid import uuid4

from arc_bridge_agent.schemas import (
    ConversionDecision,
    ConversionDecisionRecord,
    ConversionPacket,
    DocumentType,
    OnboardingStatus,
    ParsedDocument,
)
from arc_bridge_agent.workflow.context import audit, case, save
from arc_bridge_agent.workflow.routes import route_for_conversion_decision


def receive_arc_document(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    uploaded_arc = next(
        (
            document
            for document in reversed(state.documents)
            if document.document_type == DocumentType.ARC
        ),
        None,
    )
    state.arc_document = uploaded_arc or ParsedDocument(
        document_id="arc-1",
        document_type=DocumentType.ARC,
        fields=[],
        raw_text_ref="demo:arc-1",
    )
    audit(payload, state, event_type="ARC_DOCUMENT_RECEIVED", actor_type="user", message="Received ARC document")
    return save(payload, state)


def parse_arc_document(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    audit(payload, state, event_type="ARC_DOCUMENT_PARSED", actor_type="parser", message="Parsed ARC document")
    return save(payload, state)


def create_conversion_packet(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    comparison_result, officer_checkpoints = _compare_arc_with_onboarding(state)
    state.conversion_packet = ConversionPacket(
        packet_id=f"conversion-{uuid4().hex[:8]}",
        case_id=state.case_id,
        comparison_result=comparison_result,
        officer_checkpoints=officer_checkpoints,
    )
    state.onboarding_status = OnboardingStatus.ARC_CONVERSION_READY
    audit(
        payload,
        state,
        event_type="CONVERSION_PACKET_CREATED",
        actor_type="agent",
        message="Created ARC conversion packet",
        audit_payload=state.conversion_packet,
    )
    return save(payload, state)


def _compare_arc_with_onboarding(state) -> tuple[str, list[str]]:
    """Compares extracted ARC identity fields with the onboarding record.

    The packet reports what was actually compared; when nothing comparable
    was extracted it says so instead of claiming a match.
    """
    base_checkpoints = ["verify_arc_identity", "review_pre_arc_exception_history"]
    arc_fields = (
        {field.field_name: field.value for field in state.arc_document.fields}
        if state.arc_document is not None
        else {}
    )
    matches: list[str] = []
    mismatches: list[str] = []
    for field_name, onboarding_value in (
        ("full_name", state.applicant.full_name),
        ("birth_date", state.applicant.birth_date),
    ):
        arc_value = arc_fields.get(field_name)
        if not arc_value or not onboarding_value:
            continue
        if _normalized_identity(arc_value) == _normalized_identity(onboarding_value):
            matches.append(field_name)
        else:
            mismatches.append(
                f"{field_name}: ARC '{arc_value}' differs from onboarding '{onboarding_value}'"
            )

    if mismatches:
        return (
            "ARC identity fields do not fully match the onboarding record: "
            + "; ".join(mismatches),
            ["resolve_arc_identity_mismatch", *base_checkpoints],
        )
    if matches:
        return (
            "ARC identity fields ("
            + ", ".join(matches)
            + ") match the onboarding record; officer conversion decision required.",
            base_checkpoints,
        )
    return (
        "No comparable identity fields were extracted from the ARC document; "
        "the officer must verify the ARC against the onboarding record manually.",
        base_checkpoints,
    )


def _normalized_identity(value: str) -> str:
    return " ".join(value.strip().lower().split())


def _upgrade_account_to_standard(payload: dict[str, Any], state) -> None:
    # An approved conversion changes the actual banking account type; the UI
    # reads the account record instead of inferring the tier from case state.
    repository = payload.get("policy_repository")
    if (
        state.limited_account is None
        or repository is None
        or not hasattr(repository, "upgrade_banking_account_to_standard")
    ):
        return
    try:
        repository.upgrade_banking_account_to_standard(state.limited_account.account_id)
    except KeyError:
        # The CLI demo's state-only mock account has no banking record.
        return


def wait_for_conversion_decision(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    # Only the CLI demo plays the officer, and never over a real decision.
    if payload.get("demo_auto_decisions") and "pending_conversion_decision" not in payload:
        payload["pending_conversion_decision"] = ConversionDecisionRecord(
            decision_id=f"conversion-decision-{uuid4().hex[:8]}",
            case_id=state.case_id,
            decision=ConversionDecision.APPROVED_CONVERSION,
            decision_reason="Demo officer approved ARC conversion after packet review.",
        ).model_dump(mode="json")
    return save(payload, state)


def apply_conversion_decision(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    if "pending_conversion_decision" not in payload:
        raise RuntimeError("Conversion decision is required before completing the case.")
    decision = ConversionDecisionRecord.model_validate(payload["pending_conversion_decision"])
    state.conversion_decision = decision
    payload["conversion_route"] = route_for_conversion_decision(decision).value
    audit(
        payload,
        state,
        event_type="CONVERSION_DECISION_RECORDED",
        actor_type="officer",
        message="Recorded conversion decision",
        audit_payload=decision,
    )
    return save(payload, state)


def complete_case(payload: dict[str, Any]) -> dict[str, Any]:
    state = case(payload)
    if state.conversion_decision is None:
        raise RuntimeError("Conversion decision is required before completing the case.")
    _upgrade_account_to_standard(payload, state)
    state.onboarding_status = OnboardingStatus.COMPLETED
    audit(
        payload,
        state,
        event_type="CASE_COMPLETED",
        actor_type="agent",
        message="Completed demo case",
        audit_payload={"status": state.onboarding_status.value},
    )
    return save(payload, state)
