from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from arc_bridge_agent.api.app import create_app
from arc_bridge_agent.sample_cases import sample_applicant, sample_documents
from arc_bridge_agent.schemas import (
    CaseState,
    ConversionDecision,
    DocumentType,
    ExceptionDecision,
    OfficerDecision,
    OfficerReviewSummaryDraft,
    OnboardingStatus,
    RecoveryActionDraft,
    SupplementRequestDraft,
)


class FakeReasoningClient:
    def generate_supplement_request(self, *, case_id, findings, playbook, customer_language="English"):
        return SupplementRequestDraft(
            case_id=case_id,
            model="fake-model",
            confidence=0.9,
            rationale="missing documents require a supplement request",
            source_refs=[finding.finding_id for finding in findings],
            message="Please submit the missing document for officer review.",
            requested_documents=[DocumentType.RESIDENCE_PROOF],
            related_findings=[finding.finding_id for finding in findings],
        )

    def generate_officer_summary(self, *, case_id, findings, playbook):
        return OfficerReviewSummaryDraft(
            case_id=case_id,
            model="fake-model",
            confidence=0.9,
            rationale="summary based on rule findings",
            source_refs=[finding.finding_id for finding in findings],
            summary="The case has findings that require officer review.",
            officer_checkpoints=playbook.officer_checkpoints,
            finding_ids=[finding.finding_id for finding in findings],
        )

    def generate_recovery_explanation(self, *, case_id, risk_signals, actions, playbook):
        return RecoveryActionDraft(
            case_id=case_id,
            model="fake-model",
            confidence=0.9,
            rationale="actions are constrained to the playbook action set",
            source_refs=risk_signals,
            explanation="Officer review is needed for the transaction exception.",
            actions=actions,
            risk_signals=risk_signals,
        )


def client_for(tmp_path: Path) -> TestClient:
    database_url = f"sqlite:///{tmp_path / 'arc_bridge_api.sqlite3'}"
    app = create_app(database_url=database_url, reasoning_client=FakeReasoningClient())
    return TestClient(app)


def test_case_creation_persists_case_and_initial_snapshot(tmp_path: Path):
    client = client_for(tmp_path)

    response = client.post(
        "/cases",
        json={
            "playbook_id": "student",
            "applicant": sample_applicant("student").model_dump(mode="json"),
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["playbook_id"] == "student"
    assert body["run_status"] == "created"
    assert body["onboarding_status"] == OnboardingStatus.CASE_CREATED.value

    snapshots = client.get(f"/cases/{body['case_id']}/snapshots").json()
    assert len(snapshots) == 1
    restored = CaseState.model_validate(snapshots[0]["state"])
    assert restored.case_id == body["case_id"]
    assert restored.applicant.full_name == "Zhang Wei"


def test_structured_document_input_is_saved_and_reflected_in_case_state(tmp_path: Path):
    client = client_for(tmp_path)
    case = client.post(
        "/cases",
        json={
            "playbook_id": "student",
            "applicant": sample_applicant("student").model_dump(mode="json"),
        },
    ).json()
    document = sample_documents("student")[0]

    response = client.post(
        f"/cases/{case['case_id']}/documents",
        json={"document": document.model_dump(mode="json")},
    )

    assert response.status_code == 201
    assert response.json()["document_id"] == document.document_id

    case_detail = client.get(f"/cases/{case['case_id']}").json()
    restored = CaseState.model_validate(case_detail["state"])
    assert [doc.document_id for doc in restored.documents] == [document.document_id]
    assert restored.documents[0].document_type == DocumentType.PASSPORT


def test_unknown_playbook_returns_bad_request(tmp_path: Path):
    client = client_for(tmp_path)

    response = client.post(
        "/cases",
        json={
            "playbook_id": "unsupported",
            "applicant": sample_applicant("student").model_dump(mode="json"),
        },
    )

    assert response.status_code == 400
    assert "Unknown playbook" in response.json()["detail"]


def test_api_workflow_stops_at_each_human_gate_and_completes(tmp_path: Path):
    client = client_for(tmp_path)
    case = client.post("/demo/cases/student").json()
    case_id = case["case_id"]

    onboarding_run = client.post(f"/cases/{case_id}/run").json()
    assert onboarding_run["run_status"] == "waiting_human"
    assert onboarding_run["gate"]["gate_type"] == "onboarding_officer_decision"

    gates = client.get(f"/cases/{case_id}/gates").json()
    assert [gate["gate_type"] for gate in gates] == ["onboarding_officer_decision"]

    settlement_run = client.post(
        f"/cases/{case_id}/gates/{onboarding_run['gate']['gate_id']}/decisions",
        json={
            "decision_type": OfficerDecision.APPROVED_LIMITED_ACCOUNT.value,
            "decision_reason": "Officer confirmed the review packet.",
            "reviewed_findings": [],
        },
    ).json()
    assert settlement_run["run_status"] == "waiting_human"
    assert settlement_run["gate"]["gate_type"] == "transaction_exception_review"

    conversion_run = client.post(
        f"/cases/{case_id}/gates/{settlement_run['gate']['gate_id']}/decisions",
        json={
            "decision": ExceptionDecision.APPROVE_EXCEPTION.value,
            "officer_notes": "Officer approved the exception recovery path.",
        },
    ).json()
    assert conversion_run["run_status"] == "waiting_human"
    assert conversion_run["gate"]["gate_type"] == "arc_conversion_decision"

    completed_run = client.post(
        f"/cases/{case_id}/gates/{conversion_run['gate']['gate_id']}/decisions",
        json={
            "decision": ConversionDecision.APPROVED_CONVERSION.value,
            "decision_reason": "ARC identity matched onboarding history.",
        },
    ).json()
    assert completed_run["run_status"] == "completed"
    assert completed_run["onboarding_status"] == OnboardingStatus.COMPLETED.value

    case_detail = client.get(f"/cases/{case_id}").json()
    final_state = CaseState.model_validate(case_detail["state"])
    assert final_state.officer_decision is not None
    assert final_state.exception_review_decisions
    assert final_state.conversion_decision is not None
    assert final_state.transaction_events
    transactions = client.app.state.repository.list_transactions(case_id)
    assert len(transactions) == 1
    assert transactions[0].event_json["purpose_id"] == "housing_deposit"

    audit_events = client.get(f"/cases/{case_id}/audit-events").json()
    event_types = {event["event_type"] for event in audit_events}
    assert {
        "REVIEW_PACKET_CREATED",
        "EXCEPTION_REVIEW_PACKET_CREATED",
        "CONVERSION_PACKET_CREATED",
        "CASE_COMPLETED",
    }.issubset(event_types)

    snapshots = client.get(f"/cases/{case_id}/snapshots").json()
    assert len(snapshots) >= 3
    assert CaseState.model_validate(snapshots[-1]["state"]).onboarding_status == OnboardingStatus.COMPLETED
