from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from arc_bridge_agent.api.app import create_app
from arc_bridge_agent.persistence.database import create_database_engine, create_session_factory, initialize_database
from arc_bridge_agent.persistence.repositories import ArcBridgeRepository
from arc_bridge_agent.sample_cases import sample_applicant
from arc_bridge_agent.schemas import (
    DocumentType,
    ExtractedField,
    OfficerReviewSummaryDraft,
    ParsedDocument,
    PolicyGroundedAssessment,
    SupplementRequestDraft,
)


class FakeDocumentParser:
    def parse_document(self, path: Path, document_type: DocumentType) -> ParsedDocument:
        parsed_type = DocumentType(document_type)
        document_id = Path(path).stem
        return ParsedDocument(
            document_id=document_id,
            document_type=parsed_type,
            fields=[
                ExtractedField(
                    document_id=document_id,
                    document_type=parsed_type,
                    field_name="full_name",
                    value="ZHANG WEI",
                    confidence=0.9,
                    evidence_ref=f"{document_id}:full_name",
                )
            ],
            raw_text_ref=f"fake_parser:{Path(path).name}",
        )


class FakeCustomerReasoningClient:
    def generate_supplement_request(
        self,
        *,
        case_id: str,
        findings: list[Any],
        playbook: Any,
        customer_language: str = "English",
    ) -> SupplementRequestDraft:
        return SupplementRequestDraft(
            case_id=case_id,
            model="fake-model",
            confidence=0.9,
            rationale=f"missing documents require supplement in {customer_language}",
            source_refs=[finding.finding_id for finding in findings],
            message="Please submit the missing document for officer review.",
            requested_documents=[DocumentType.RESIDENCE_PROOF],
            related_findings=[finding.finding_id for finding in findings],
        )

    def generate_officer_summary(
        self,
        *,
        case_id: str,
        findings: list[Any],
        playbook: Any,
    ) -> OfficerReviewSummaryDraft:
        return OfficerReviewSummaryDraft(
            case_id=case_id,
            model="fake-model",
            confidence=0.9,
            rationale="summary based on findings",
            source_refs=[finding.finding_id for finding in findings],
            summary="Officer should review the case findings.",
            officer_checkpoints=playbook.officer_checkpoints,
            finding_ids=[finding.finding_id for finding in findings],
        )

    def generate_policy_grounded_assessment(
        self,
        *,
        case_id: str,
        playbook: Any,
        findings: list[Any],
        policy_refs: list[Any],
    ) -> PolicyGroundedAssessment:
        return PolicyGroundedAssessment(
            case_id=case_id,
            playbook_id=playbook.playbook_id,
            model="fake-model",
            confidence=0.8,
            rationale="assessment grounded in retrieved policy refs",
            source_refs=[ref.chunk_id for ref in policy_refs],
            related_finding_ids=[finding.finding_id for finding in findings],
            retrieved_policy_refs=policy_refs,
            summary="Policy refs indicate officer review checkpoints for this case.",
            officer_checkpoints=["Compare submitted documents with retrieved policy refs."],
            limitations=[],
        )

    def generate_customer_status_answer(
        self,
        *,
        case_id: str,
        question: str,
        context: dict[str, Any],
        retrieved_refs: list[dict[str, str]],
    ) -> dict[str, Any]:
        gate = context["pending_gate"]
        return {
            "answer": (
                "현재 온보딩 심사는 담당자 확인 단계입니다. "
                "거주 증빙 원본 확인이 필요한 상태이며, 담당자 검토 결과가 화면에 반영됩니다."
            ),
            "rationale": f"Answered from {gate['gate_type']} for {question}",
            "confidence": 0.86,
            "sources": ["case_state", "pending_gate", *[ref["source_id"] for ref in retrieved_refs]],
            "suggested_actions": ["담당자 검토 결과를 기다려 주세요.", "거주 증빙 원본을 준비해 주세요."],
        }


class RecordingCustomerReasoningClient(FakeCustomerReasoningClient):
    def __init__(self):
        self.contexts: list[dict[str, Any]] = []

    def generate_customer_status_answer(
        self,
        *,
        case_id: str,
        question: str,
        context: dict[str, Any],
        retrieved_refs: list[dict[str, str]],
    ) -> dict[str, Any]:
        self.contexts.append(context)
        return super().generate_customer_status_answer(
            case_id=case_id,
            question=question,
            context=context,
            retrieved_refs=retrieved_refs,
        )


class UnsafeCustomerReasoningClient(FakeCustomerReasoningClient):
    def generate_customer_status_answer(
        self,
        *,
        case_id: str,
        question: str,
        context: dict[str, Any],
        retrieved_refs: list[dict[str, str]],
    ) -> dict[str, Any]:
        return {
            "answer": "승인될 것입니다. 송금 가능합니다.",
            "rationale": "unsafe final decision wording",
            "confidence": 0.7,
            "sources": ["case_state"],
            "suggested_actions": ["바로 송금하세요."],
        }


def client_for_chat(tmp_path: Path, *, reasoning_client: Any | None = None) -> TestClient:
    database_url = f"sqlite:///{tmp_path / 'chat.sqlite3'}"
    app = create_app(
        database_url=database_url,
        reasoning_client=reasoning_client or FakeCustomerReasoningClient(),
        document_parser=FakeDocumentParser(),
        upload_storage_root=tmp_path / "storage" / "uploads",
    )
    return TestClient(app)


def create_student_case_waiting_for_officer(client: TestClient) -> str:
    response = client.post(
        "/cases",
        json={
            "playbook_id": "student",
            "applicant": sample_applicant("student").model_dump(mode="json"),
        },
    )
    assert response.status_code == 201
    case_id = response.json()["case_id"]
    for document_type in (
        DocumentType.PASSPORT,
        DocumentType.VISA,
        DocumentType.ADMISSION_LETTER,
        DocumentType.TUITION_INVOICE,
    ):
        upload = client.post(
            f"/cases/{case_id}/document-files",
            data={"document_type": document_type.value},
            files={"file": (f"{document_type.value}.pdf", b"document text\n", "application/pdf")},
        )
        assert upload.status_code == 201
    run = client.post(f"/cases/{case_id}/run")
    assert run.status_code == 200
    assert run.json()["run_status"] == "waiting_human"
    return case_id


def test_customer_chat_explains_current_gate_and_persists_history(tmp_path: Path):
    client = client_for_chat(tmp_path)
    case_id = create_student_case_waiting_for_officer(client)
    before = client.get(f"/cases/{case_id}").json()

    response = client.post(
        f"/chat/customer/{case_id}/messages",
        json={"message": "왜 심사 대기인가요?"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["case_id"] == case_id
    assert body["question"] == "왜 심사 대기인가요?"
    assert "담당자 확인 단계" in body["answer"]
    assert body["current_status"]["gate_type"] == "onboarding_officer_decision"
    assert "case_state" in body["sources"]
    assert body["suggested_actions"]

    after = client.get(f"/cases/{case_id}").json()
    assert after["run_status"] == before["run_status"]
    assert after["current_node"] == before["current_node"]
    assert after["next_node"] == before["next_node"]

    history = client.get(f"/chat/customer/{case_id}/messages")
    assert history.status_code == 200
    assert history.json()["messages"][0]["answer"] == body["answer"]


def test_customer_chat_passes_recent_conversation_to_the_reasoner(tmp_path: Path):
    reasoner = RecordingCustomerReasoningClient()
    client = client_for_chat(tmp_path, reasoning_client=reasoner)
    case_id = create_student_case_waiting_for_officer(client)

    first = client.post(
        f"/chat/customer/{case_id}/messages",
        json={"message": "왜 심사 대기인가요?"},
    )
    assert first.status_code == 200
    follow_up = client.post(
        f"/chat/customer/{case_id}/messages",
        json={"message": "그럼 제가 뭘 준비하면 되나요?"},
    )
    assert follow_up.status_code == 200

    assert reasoner.contexts[0]["recent_conversation"] == []
    history = reasoner.contexts[1]["recent_conversation"]
    assert history[-1]["question"] == "왜 심사 대기인가요?"
    assert history[-1]["answer"] == first.json()["answer"]


def test_customer_chat_rejects_unknown_case(tmp_path: Path):
    client = client_for_chat(tmp_path)

    response = client.post(
        "/chat/customer/case-missing/messages",
        json={"message": "지금 상태가 뭐예요?"},
    )

    assert response.status_code == 404


def test_customer_chat_replaces_prohibited_financial_decision_claims(tmp_path: Path):
    client = client_for_chat(tmp_path, reasoning_client=UnsafeCustomerReasoningClient())
    case_id = create_student_case_waiting_for_officer(client)

    response = client.post(
        f"/chat/customer/{case_id}/messages",
        json={"message": "승인될까요?"},
    )

    assert response.status_code == 200
    body = response.json()
    assert "승인될 것입니다" not in body["answer"]
    assert "송금 가능합니다" not in body["answer"]
    assert "담당자 검토 상태" in body["answer"]
    assert body["prohibited_decision_claims"]
