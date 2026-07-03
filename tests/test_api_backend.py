from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import inspect, text

from arc_bridge_agent.api.app import create_app
from arc_bridge_agent.api.routes.events import officer_event_stream
from arc_bridge_agent.persistence.database import create_database_engine, initialize_database
from arc_bridge_agent.persistence.models import Base, DocumentRecord
from arc_bridge_agent.sample_cases import sample_applicant, sample_documents
from arc_bridge_agent.schemas import (
    CaseState,
    ConversionDecision,
    DocumentType,
    ExtractedField,
    ExceptionDecision,
    OfficerDecision,
    OfficerReviewSummaryDraft,
    OnboardingStatus,
    ParsedDocument,
    RecoveryActionDraft,
    SupplementRequestDraft,
)
from arc_bridge_agent.services.file_storage import LocalFileStorage
from arc_bridge_agent.services.realtime import connected_event, format_sse_event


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


class FakeDocumentParser:
    def __init__(self, *, fail: bool = False, fail_on_call: int | None = None):
        self.fail = fail
        self.fail_on_call = fail_on_call
        self.calls = []

    def parse_document(self, path, document_type):
        self.calls.append(Path(path))
        if self.fail or (self.fail_on_call is not None and len(self.calls) == self.fail_on_call):
            raise RuntimeError("parser service unavailable")
        normalized_type = DocumentType(document_type)
        document_id = Path(path).stem
        values_by_type = {
            DocumentType.PASSPORT: {"full_name": "ZHANG WEI", "birth_date": "2001-03-15"},
            DocumentType.VISA: {"full_name": "ZHANG WEI", "visa_type": "D-2"},
            DocumentType.ADMISSION_LETTER: {
                "student_name": "WEI ZHANG",
                "school_name": "Jeonbuk Global University",
            },
            DocumentType.TUITION_INVOICE: {"student_name": "WEI ZHANG", "amount": "3500000"},
            DocumentType.RESIDENCE_PROOF: {
                "resident_name": "ZHANG WEI",
                "address": "Jeonju Dormitory",
            },
        }
        return ParsedDocument(
            document_id=document_id,
            document_type=normalized_type,
            fields=[
                ExtractedField(
                    document_id=document_id,
                    document_type=normalized_type,
                    field_name=field_name,
                    value=value,
                    confidence=0.9,
                    evidence_ref=f"{document_id}:{field_name}",
                )
                for field_name, value in values_by_type.get(normalized_type, {}).items()
            ],
            raw_text_ref=f"fake_parser:{Path(path).name}",
        )


class InvalidSchemaDocumentParser:
    def parse_document(self, path, document_type):
        return {"document_id": Path(path).stem}


class RecordingRealtimeBroker:
    def __init__(self):
        self.events = []

    def publish(self, event):
        self.events.append(event)


def client_for(tmp_path: Path, *, document_parser=None) -> TestClient:
    database_url = f"sqlite:///{tmp_path / 'arc_bridge_api.sqlite3'}"
    app = create_app(
        database_url=database_url,
        reasoning_client=FakeReasoningClient(),
        document_parser=document_parser or FakeDocumentParser(),
        upload_storage_root=tmp_path / "storage" / "uploads",
    )
    return TestClient(app)


def client_for_with_broker(tmp_path: Path, broker, *, document_parser=None) -> TestClient:
    database_url = f"sqlite:///{tmp_path / 'arc_bridge_api.sqlite3'}"
    app = create_app(
        database_url=database_url,
        reasoning_client=FakeReasoningClient(),
        document_parser=document_parser or FakeDocumentParser(),
        upload_storage_root=tmp_path / "storage" / "uploads",
        realtime_event_broker=broker,
    )
    return TestClient(app)


def batch_pdf_files(*document_types: DocumentType):
    return [
        (
            "files",
            (
                f"customer-{document_type.value}.pdf",
                b"document text\n",
                "application/pdf",
            ),
        )
        for document_type in document_types
    ]


def batch_document_type_data(*document_types: DocumentType | str):
    return [
        (
            "document_types",
            (None, document_type.value if isinstance(document_type, DocumentType) else document_type),
        )
        for document_type in document_types
    ]


def batch_multipart(document_types, files):
    return batch_document_type_data(*document_types) + list(files)


def create_api_case(client: TestClient, playbook_id: str):
    response = client.post(
        "/cases",
        json={
            "playbook_id": playbook_id,
            "applicant": sample_applicant(playbook_id).model_dump(mode="json"),
        },
    )
    assert response.status_code == 201
    return response.json()


def create_limited_account(client: TestClient, case_id: str):
    response = client.post(f"/banking/cases/{case_id}/limited-account")
    assert response.status_code == 201
    return response.json()


def deposit(client: TestClient, account_id: str, amount: int):
    response = client.post(
        f"/banking/accounts/{account_id}/deposits",
        json={"amount": amount, "currency": "KRW"},
    )
    assert response.status_code == 201
    return response.json()


def upload_student_required_documents(client: TestClient, case_id: str):
    for document_type in (
        DocumentType.PASSPORT,
        DocumentType.VISA,
        DocumentType.ADMISSION_LETTER,
        DocumentType.TUITION_INVOICE,
        DocumentType.RESIDENCE_PROOF,
    ):
        response = client.post(
            f"/cases/{case_id}/document-files",
            data={"document_type": document_type.value},
            files={
                "file": (
                    f"{document_type.value}.pdf",
                    b"document text\n",
                    "application/pdf",
                )
            },
        )
        assert response.status_code == 201


def realtime_event_types(broker: RecordingRealtimeBroker) -> list[str]:
    return [event.event_type for event in broker.events]


def test_officer_event_stream_opens_as_sse(tmp_path: Path):
    client = client_for(tmp_path)

    assert "get" in client.app.openapi()["paths"]["/events/officer"]
    response = officer_event_stream(client.app.state.realtime_event_broker)
    frame = format_sse_event(connected_event(scope="officer"))

    assert response.media_type == "text/event-stream"
    assert response.headers["cache-control"] == "no-cache"
    assert "event: connected" in frame
    assert "data: " in frame


def test_customer_event_stream_rejects_unknown_case_with_case_error(tmp_path: Path):
    client = client_for(tmp_path)

    response = client.get("/events/customer/case-missing")

    assert response.status_code == 404
    assert response.json()["detail"] == "case_not_found"


def test_realtime_broker_receives_gate_created_and_resolved_events(tmp_path: Path):
    broker = RecordingRealtimeBroker()
    client = client_for_with_broker(tmp_path, broker)
    case = create_api_case(client, "student")
    case_id = case["case_id"]
    upload_student_required_documents(client, case_id)

    run = client.post(f"/cases/{case_id}/run").json()
    gate_id = run["gate"]["gate_id"]

    created_events = [
        event
        for event in broker.events
        if event.event_type == "officer_task_created" and event.gate_id == gate_id
    ]
    assert created_events
    assert created_events[0].case_id == case_id
    assert "case_updated" in realtime_event_types(broker)

    decision = client.post(
        f"/cases/{case_id}/gates/{gate_id}/decisions?mode=interactive",
        json={
            "decision_type": OfficerDecision.APPROVED_LIMITED_ACCOUNT.value,
            "decision_reason": "Officer approved onboarding for realtime demo.",
            "reviewed_findings": [],
        },
    )

    assert decision.status_code == 200
    assert any(
        event.event_type == "officer_task_resolved" and event.gate_id == gate_id
        for event in broker.events
    )
    assert realtime_event_types(broker).count("case_updated") >= 2


def test_realtime_broker_receives_banking_and_transaction_review_events(tmp_path: Path):
    broker = RecordingRealtimeBroker()
    client = client_for_with_broker(tmp_path, broker)
    case = create_api_case(client, "student")
    account = create_limited_account(client, case["case_id"])
    deposit(client, account["account_id"], 10_000_000)

    transfer = client.post(
        f"/banking/accounts/{account['account_id']}/transfers",
        json={
            "amount": 8_000_000,
            "currency": "KRW",
            "purpose_id": "housing_deposit",
            "payee_name": "Park Jisoo",
            "expected_payee_name": "Park Jisoo",
            "evidence_document_types": [],
        },
    ).json()
    gate_id = transfer["agent_result_json"]["gate"]["gate_id"]

    event_types = realtime_event_types(broker)
    assert event_types.count("banking_updated") >= 3
    assert any(
        event.event_type == "officer_task_created" and event.gate_id == gate_id
        for event in broker.events
    )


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


def test_document_file_upload_saves_file_parses_document_and_lists_documents(tmp_path: Path):
    client = client_for(tmp_path)
    case = client.post(
        "/cases",
        json={
            "playbook_id": "student",
            "applicant": sample_applicant("student").model_dump(mode="json"),
        },
    ).json()
    structured_document = sample_documents("student")[0]
    structured_response = client.post(
        f"/cases/{case['case_id']}/documents",
        json={"document": structured_document.model_dump(mode="json")},
    )
    assert structured_response.status_code == 201

    response = client.post(
        f"/cases/{case['case_id']}/document-files",
        data={"document_type": DocumentType.VISA.value},
        files={"file": ("customer-name.pdf", b"Visa Type: D-2\n", "application/pdf")},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["case_id"] == case["case_id"]
    assert body["document_type"] == DocumentType.VISA.value
    assert body["source_type"] == "uploaded_file"
    assert body["filename"] == "customer-name.pdf"
    assert body["file_hash"]
    assert "file_path" not in body
    assert body["parsed_document"]["document_id"] == body["document_id"]
    assert body["parsed_document"]["document_type"] == DocumentType.VISA.value

    documents = client.get(f"/cases/{case['case_id']}/documents").json()
    assert [doc["source_type"] for doc in documents] == ["structured_json", "uploaded_file"]
    uploaded = documents[1]
    assert uploaded["filename"] == "customer-name.pdf"
    assert uploaded["file_hash"] == body["file_hash"]
    assert "file_path" not in uploaded
    assert uploaded["parsed_document"]["document_id"] == body["document_id"]

    db_documents = client.app.state.repository.list_documents(case["case_id"])
    db_uploaded = next(doc for doc in db_documents if doc.source_type == "uploaded_file")
    assert db_uploaded.original_filename == "customer-name.pdf"
    assert db_uploaded.file_hash == body["file_hash"]
    assert db_uploaded.file_path
    stored_file = Path(db_uploaded.file_path)
    assert stored_file.exists()
    assert stored_file.name == "original.pdf"
    assert "customer-name" not in str(stored_file)
    assert db_uploaded.parsed_document_json["document_id"] == body["document_id"]

    case_detail = client.get(f"/cases/{case['case_id']}").json()
    restored = CaseState.model_validate(case_detail["state"])
    assert body["document_id"] in {document.document_id for document in restored.documents}


def test_uploaded_document_can_be_downloaded_by_case_and_document_id(tmp_path: Path):
    client = client_for(tmp_path)
    case = client.post(
        "/cases",
        json={
            "playbook_id": "student",
            "applicant": sample_applicant("student").model_dump(mode="json"),
        },
    ).json()
    original_bytes = b"%PDF-1.4\npassport-original\n"
    upload_response = client.post(
        f"/cases/{case['case_id']}/document-files",
        data={"document_type": DocumentType.PASSPORT.value},
        files={"file": ("customer-passport.pdf", original_bytes, "application/pdf")},
    )
    assert upload_response.status_code == 201
    document_id = upload_response.json()["document_id"]

    download_response = client.get(
        f"/cases/{case['case_id']}/documents/{document_id}/download"
    )

    assert download_response.status_code == 200
    assert download_response.content == original_bytes
    assert "attachment" in download_response.headers["content-disposition"]
    assert "customer-passport.pdf" in download_response.headers["content-disposition"]

    other_case = client.post(
        "/cases",
        json={
            "playbook_id": "student",
            "applicant": sample_applicant("student").model_dump(mode="json"),
        },
    ).json()
    cross_case_response = client.get(
        f"/cases/{other_case['case_id']}/documents/{document_id}/download"
    )
    assert cross_case_response.status_code == 404


def test_document_download_returns_404_when_document_has_no_stored_file(tmp_path: Path):
    client = client_for(tmp_path)
    case = client.post(
        "/cases",
        json={
            "playbook_id": "student",
            "applicant": sample_applicant("student").model_dump(mode="json"),
        },
    ).json()
    document = sample_documents("student")[0]
    structured_response = client.post(
        f"/cases/{case['case_id']}/documents",
        json={"document": document.model_dump(mode="json")},
    )
    assert structured_response.status_code == 201

    download_response = client.get(
        f"/cases/{case['case_id']}/documents/{document.document_id}/download"
    )

    assert download_response.status_code == 404


def test_document_download_returns_404_when_stored_path_is_outside_upload_root(tmp_path: Path):
    client = client_for(tmp_path)
    case = client.post(
        "/cases",
        json={
            "playbook_id": "student",
            "applicant": sample_applicant("student").model_dump(mode="json"),
        },
    ).json()
    upload_response = client.post(
        f"/cases/{case['case_id']}/document-files",
        data={"document_type": DocumentType.PASSPORT.value},
        files={"file": ("customer-passport.pdf", b"%PDF-1.4\noutside\n", "application/pdf")},
    )
    assert upload_response.status_code == 201
    document_id = upload_response.json()["document_id"]
    outside_path = tmp_path / "outside-root.pdf"
    outside_path.write_bytes(b"%PDF-1.4\noutside-root\n")
    with client.app.state.repository.session_factory() as session:
        record = session.get(DocumentRecord, document_id)
        assert record is not None
        record.file_path = outside_path.as_posix()
        session.commit()

    download_response = client.get(
        f"/cases/{case['case_id']}/documents/{document_id}/download"
    )

    assert download_response.status_code == 404


def test_document_download_returns_404_when_stored_file_is_missing(tmp_path: Path):
    client = client_for(tmp_path)
    case = client.post(
        "/cases",
        json={
            "playbook_id": "student",
            "applicant": sample_applicant("student").model_dump(mode="json"),
        },
    ).json()
    upload_response = client.post(
        f"/cases/{case['case_id']}/document-files",
        data={"document_type": DocumentType.PASSPORT.value},
        files={"file": ("customer-passport.pdf", b"%PDF-1.4\nmissing\n", "application/pdf")},
    )
    assert upload_response.status_code == 201
    document_id = upload_response.json()["document_id"]
    record = next(
        document
        for document in client.app.state.repository.list_documents(case["case_id"])
        if document.document_id == document_id
    )
    assert record.file_path
    Path(record.file_path).unlink()

    download_response = client.get(
        f"/cases/{case['case_id']}/documents/{document_id}/download"
    )

    assert download_response.status_code == 404


def test_upload_filename_is_sanitized_and_falls_back_when_empty(tmp_path: Path):
    storage = LocalFileStorage(root=tmp_path / "storage" / "uploads")

    sanitized = storage.save_upload(
        case_id="case-1",
        document_id="doc-passport",
        filename="C:\\fakepath\\\r\ncustomer-passport.pdf",
        content=b"%PDF-1.4\nsafe-name\n",
    )
    fallback_candidate = storage.save_upload(
        case_id="case-1",
        document_id="doc-visa",
        filename=" .pdf",
        content=b"%PDF-1.4\nfallback-name\n",
    )
    long_candidate = storage.save_upload(
        case_id="case-1",
        document_id="doc-long",
        filename=f"{'x' * 180}.pdf",
        content=b"%PDF-1.4\nlong-name\n",
    )

    assert sanitized.original_filename == "customer-passport.pdf"
    assert fallback_candidate.original_filename is None
    assert long_candidate.original_filename is not None
    assert len(long_candidate.original_filename) <= 120
    assert long_candidate.original_filename.endswith(".pdf")


def test_batch_document_file_upload_saves_parses_and_commits_once(tmp_path: Path):
    client = client_for(tmp_path)
    case = client.post(
        "/cases",
        json={
            "playbook_id": "student",
            "applicant": sample_applicant("student").model_dump(mode="json"),
        },
    ).json()
    structured_document = sample_documents("student")[0]
    structured_response = client.post(
        f"/cases/{case['case_id']}/documents",
        json={"document": structured_document.model_dump(mode="json")},
    )
    assert structured_response.status_code == 201
    snapshots_before = client.get(f"/cases/{case['case_id']}/snapshots").json()

    response = client.post(
        f"/cases/{case['case_id']}/document-files/batch",
        files=batch_multipart(
            (
                DocumentType.VISA,
                DocumentType.ADMISSION_LETTER,
                DocumentType.TUITION_INVOICE,
            ),
            batch_pdf_files(
                DocumentType.VISA,
                DocumentType.ADMISSION_LETTER,
                DocumentType.TUITION_INVOICE,
            ),
        ),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["case_id"] == case["case_id"]
    assert len(body["documents"]) == 3

    uploaded_ids = set()
    for document in body["documents"]:
        uploaded_ids.add(document["document_id"])
        assert document["case_id"] == case["case_id"]
        assert document["source_type"] == "uploaded_file"
        assert document["filename"] == f"customer-{document['document_type']}.pdf"
        assert document["file_hash"]
        assert "file_path" not in document
        assert document["parsed_document"]["document_id"] == document["document_id"]
        assert document["parsed_document"]["document_type"] == document["document_type"]

    documents = client.get(f"/cases/{case['case_id']}/documents").json()
    assert [document["source_type"] for document in documents] == [
        "structured_json",
        "uploaded_file",
        "uploaded_file",
        "uploaded_file",
    ]
    assert uploaded_ids.issubset({document["document_id"] for document in documents})

    db_documents = client.app.state.repository.list_documents(case["case_id"])
    db_uploaded = [document for document in db_documents if document.source_type == "uploaded_file"]
    assert len(db_uploaded) == 3
    for document in db_uploaded:
        assert document.original_filename == f"customer-{document.document_type}.pdf"
        assert document.file_path
        stored_file = Path(document.file_path)
        assert stored_file.exists()
        assert stored_file.name == "original.pdf"
        assert "customer-" not in str(stored_file)
        assert document.file_hash
        assert document.parsed_document_json["document_id"] == document.document_id

    case_detail = client.get(f"/cases/{case['case_id']}").json()
    restored = CaseState.model_validate(case_detail["state"])
    assert uploaded_ids.issubset({document.document_id for document in restored.documents})

    snapshots_after = client.get(f"/cases/{case['case_id']}/snapshots").json()
    assert len(snapshots_after) == len(snapshots_before) + 1


def test_upload_uses_document_type_filename_when_original_name_is_empty(tmp_path: Path):
    client = client_for(tmp_path)
    case = client.post(
        "/cases",
        json={
            "playbook_id": "student",
            "applicant": sample_applicant("student").model_dump(mode="json"),
        },
    ).json()

    response = client.post(
        f"/cases/{case['case_id']}/document-files",
        data={"document_type": DocumentType.VISA.value},
        files={"file": (" .pdf", b"Visa Type: D-2\n", "application/pdf")},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["filename"] == "visa.pdf"
    db_documents = client.app.state.repository.list_documents(case["case_id"])
    db_uploaded = next(doc for doc in db_documents if doc.source_type == "uploaded_file")
    assert db_uploaded.original_filename == "visa.pdf"


def test_initialize_database_adds_document_original_filename_column_repeatedly(tmp_path: Path):
    engine = create_database_engine(f"sqlite:///{tmp_path / 'legacy.sqlite3'}")
    with engine.begin() as connection:
        connection.execute(
            text(
                """
                CREATE TABLE documents (
                    document_id VARCHAR PRIMARY KEY,
                    case_id VARCHAR NOT NULL,
                    document_type VARCHAR NOT NULL,
                    source_type VARCHAR NOT NULL,
                    parsed_document_json JSON NOT NULL,
                    file_path VARCHAR,
                    file_hash VARCHAR,
                    created_at DATETIME
                )
                """
            )
        )

    initialize_database(engine)
    initialize_database(engine)

    columns = {column["name"] for column in inspect(engine).get_columns("documents")}
    assert "original_filename" in columns


def test_initialize_database_tolerates_legacy_duplicate_pending_gates(tmp_path: Path):
    engine = create_database_engine(f"sqlite:///{tmp_path / 'legacy_gates.sqlite3'}")
    Base.metadata.create_all(engine)
    with engine.begin() as connection:
        for gate_id in ("gate-legacy-1", "gate-legacy-2"):
            connection.execute(
                text(
                    "INSERT INTO human_gate_tasks "
                    "(gate_id, case_id, gate_type, status, source_node, resume_node, summary, created_at) "
                    "VALUES (:gate_id, 'case-legacy', 'onboarding_officer_decision', 'pending', "
                    "'wait_for_officer_decision', 'apply_officer_decision', 'duplicate pending gate', "
                    "CURRENT_TIMESTAMP)"
                ),
                {"gate_id": gate_id},
            )

    initialize_database(engine)

    indexes = {index["name"] for index in inspect(engine).get_indexes("human_gate_tasks")}
    assert "uq_human_gate_tasks_pending_case" not in indexes


def test_uploaded_documents_can_drive_workflow_run(tmp_path: Path):
    client = client_for(tmp_path)
    case = client.post(
        "/cases",
        json={
            "playbook_id": "student",
            "applicant": sample_applicant("student").model_dump(mode="json"),
        },
    ).json()

    for document_type in (
        DocumentType.PASSPORT,
        DocumentType.VISA,
        DocumentType.ADMISSION_LETTER,
        DocumentType.TUITION_INVOICE,
    ):
        response = client.post(
            f"/cases/{case['case_id']}/document-files",
            data={"document_type": document_type.value},
            files={"file": (f"{document_type.value}.pdf", b"document text\n", "application/pdf")},
        )
        assert response.status_code == 201

    run = client.post(f"/cases/{case['case_id']}/run").json()

    assert run["run_status"] == "waiting_human"
    assert run["gate"]["gate_type"] == "onboarding_officer_decision"


def test_batch_uploaded_documents_can_drive_workflow_run(tmp_path: Path):
    client = client_for(tmp_path)
    case = client.post(
        "/cases",
        json={
            "playbook_id": "student",
            "applicant": sample_applicant("student").model_dump(mode="json"),
        },
    ).json()

    response = client.post(
        f"/cases/{case['case_id']}/document-files/batch",
        files=batch_multipart(
            (
                DocumentType.PASSPORT,
                DocumentType.VISA,
                DocumentType.ADMISSION_LETTER,
                DocumentType.TUITION_INVOICE,
            ),
            batch_pdf_files(
                DocumentType.PASSPORT,
                DocumentType.VISA,
                DocumentType.ADMISSION_LETTER,
                DocumentType.TUITION_INVOICE,
            ),
        ),
    )
    assert response.status_code == 201

    run = client.post(f"/cases/{case['case_id']}/run").json()

    assert run["run_status"] == "waiting_human"
    assert run["gate"]["gate_type"] == "onboarding_officer_decision"


def test_document_file_upload_rejects_invalid_document_type_extension_and_size(tmp_path: Path):
    client = client_for(tmp_path)
    case = client.post(
        "/cases",
        json={
            "playbook_id": "student",
            "applicant": sample_applicant("student").model_dump(mode="json"),
        },
    ).json()

    bad_type = client.post(
        f"/cases/{case['case_id']}/document-files",
        data={"document_type": "not_a_document"},
        files={"file": ("passport.pdf", b"document", "application/pdf")},
    )
    assert bad_type.status_code == 422

    bad_extension = client.post(
        f"/cases/{case['case_id']}/document-files",
        data={"document_type": DocumentType.PASSPORT.value},
        files={"file": ("passport.exe", b"document", "application/octet-stream")},
    )
    assert bad_extension.status_code == 400

    too_large = client.post(
        f"/cases/{case['case_id']}/document-files",
        data={"document_type": DocumentType.PASSPORT.value},
        files={"file": ("passport.pdf", b"x" * (10 * 1024 * 1024 + 1), "application/pdf")},
    )
    assert too_large.status_code == 413


def test_batch_document_file_upload_rejects_invalid_requests(tmp_path: Path):
    client = client_for(tmp_path)
    case = client.post(
        "/cases",
        json={
            "playbook_id": "student",
            "applicant": sample_applicant("student").model_dump(mode="json"),
        },
    ).json()

    no_files = client.post(
        f"/cases/{case['case_id']}/document-files/batch",
        files=batch_multipart((DocumentType.PASSPORT,), []),
    )
    assert no_files.status_code == 422

    count_mismatch = client.post(
        f"/cases/{case['case_id']}/document-files/batch",
        files=batch_multipart(
            (DocumentType.PASSPORT, DocumentType.VISA),
            batch_pdf_files(DocumentType.PASSPORT),
        ),
    )
    assert count_mismatch.status_code == 422

    bad_type = client.post(
        f"/cases/{case['case_id']}/document-files/batch",
        files=batch_multipart(("not_a_document",), batch_pdf_files(DocumentType.PASSPORT)),
    )
    assert bad_type.status_code == 422

    duplicate_type = client.post(
        f"/cases/{case['case_id']}/document-files/batch",
        files=batch_multipart(
            (DocumentType.PASSPORT, DocumentType.PASSPORT),
            [
                ("files", ("passport-a.pdf", b"document", "application/pdf")),
                ("files", ("passport-b.pdf", b"document", "application/pdf")),
            ],
        ),
    )
    assert duplicate_type.status_code == 422

    bad_extension = client.post(
        f"/cases/{case['case_id']}/document-files/batch",
        files=batch_multipart(
            (DocumentType.PASSPORT,),
            [("files", ("passport.exe", b"document", "application/octet-stream"))],
        ),
    )
    assert bad_extension.status_code == 400

    too_large = client.post(
        f"/cases/{case['case_id']}/document-files/batch",
        files=batch_multipart(
            (DocumentType.PASSPORT,),
            [("files", ("passport.pdf", b"x" * (10 * 1024 * 1024 + 1), "application/pdf"))],
        ),
    )
    assert too_large.status_code == 413


def test_parser_failure_does_not_persist_document_or_state(tmp_path: Path):
    client = client_for(tmp_path, document_parser=FakeDocumentParser(fail=True))
    case = client.post(
        "/cases",
        json={
            "playbook_id": "student",
            "applicant": sample_applicant("student").model_dump(mode="json"),
        },
    ).json()

    response = client.post(
        f"/cases/{case['case_id']}/document-files",
        data={"document_type": DocumentType.PASSPORT.value},
        files={"file": ("passport.pdf", b"document", "application/pdf")},
    )

    assert response.status_code == 502
    assert client.get(f"/cases/{case['case_id']}/documents").json() == []
    case_detail = client.get(f"/cases/{case['case_id']}").json()
    restored = CaseState.model_validate(case_detail["state"])
    assert restored.documents == []


def test_batch_parser_failure_does_not_persist_state_snapshot_or_documents(tmp_path: Path):
    parser = FakeDocumentParser(fail_on_call=2)
    client = client_for(tmp_path, document_parser=parser)
    case = client.post(
        "/cases",
        json={
            "playbook_id": "student",
            "applicant": sample_applicant("student").model_dump(mode="json"),
        },
    ).json()
    snapshots_before = client.get(f"/cases/{case['case_id']}/snapshots").json()

    response = client.post(
        f"/cases/{case['case_id']}/document-files/batch",
        files=batch_multipart(
            (DocumentType.PASSPORT, DocumentType.VISA),
            batch_pdf_files(DocumentType.PASSPORT, DocumentType.VISA),
        ),
    )

    assert response.status_code == 502
    assert len(parser.calls) == 2
    assert client.get(f"/cases/{case['case_id']}/documents").json() == []

    case_detail = client.get(f"/cases/{case['case_id']}").json()
    restored = CaseState.model_validate(case_detail["state"])
    assert restored.documents == []

    snapshots_after = client.get(f"/cases/{case['case_id']}/snapshots").json()
    assert len(snapshots_after) == len(snapshots_before)

    upload_root = tmp_path / "storage" / "uploads" / case["case_id"]
    if upload_root.exists():
        assert not list(upload_root.rglob("original.*"))


def test_batch_parser_schema_failure_returns_server_error_without_state_change(tmp_path: Path):
    client = client_for(tmp_path, document_parser=InvalidSchemaDocumentParser())
    case = client.post(
        "/cases",
        json={
            "playbook_id": "student",
            "applicant": sample_applicant("student").model_dump(mode="json"),
        },
    ).json()
    snapshots_before = client.get(f"/cases/{case['case_id']}/snapshots").json()

    response = client.post(
        f"/cases/{case['case_id']}/document-files/batch",
        files=batch_multipart(
            (DocumentType.PASSPORT,),
            batch_pdf_files(DocumentType.PASSPORT),
        ),
    )

    assert response.status_code == 500
    assert client.get(f"/cases/{case['case_id']}/documents").json() == []
    assert client.get(f"/cases/{case['case_id']}/snapshots").json() == snapshots_before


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
    # The approved conversion upgrades the actual banking account.
    assert final_state.limited_account is not None
    upgraded = client.get(f"/banking/accounts/{final_state.limited_account.account_id}").json()
    assert upgraded["account_type"] == "standard"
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


def test_officer_tasks_lists_pending_and_completed_gate_summaries(tmp_path: Path):
    client = client_for(tmp_path)
    case = client.post("/demo/cases/student").json()
    case_id = case["case_id"]

    onboarding_run = client.post(f"/cases/{case_id}/run").json()
    gate = onboarding_run["gate"]

    pending_response = client.get("/officer/tasks?status=pending")

    assert pending_response.status_code == 200
    pending_tasks = pending_response.json()["tasks"]
    assert len(pending_tasks) == 1
    onboarding_task = pending_tasks[0]
    assert onboarding_task["case_id"] == case_id
    assert onboarding_task["gate_id"] == gate["gate_id"]
    assert onboarding_task["gate_type"] == "onboarding_officer_decision"
    assert onboarding_task["status"] == "pending"
    assert onboarding_task["title"] == "온보딩 심사"
    assert onboarding_task["customer_name"] == "Zhang Wei"
    # The task body must come from the actual review packet, not canned copy.
    state = client.get(f"/cases/{case_id}").json()["state"]
    review_packet = state["review_packet"]
    assert onboarding_task["summary"] == gate["summary"] == review_packet["summary"]
    expected_reasons = [finding["message"] for finding in review_packet["findings"]] or list(
        review_packet["officer_checkpoints"]
    )
    assert onboarding_task["review_reasons"] == expected_reasons
    assert onboarding_task["risk_signals"] == sorted(
        {finding["finding_type"] for finding in review_packet["findings"]}
    )

    invalid_response = client.get("/officer/tasks?status=archived")
    assert invalid_response.status_code == 422

    settlement_run = client.post(
        f"/cases/{case_id}/gates/{gate['gate_id']}/decisions",
        json={
            "decision_type": OfficerDecision.APPROVED_LIMITED_ACCOUNT.value,
            "decision_reason": "Officer confirmed the review packet.",
            "reviewed_findings": [],
        },
    ).json()

    completed_response = client.get("/officer/tasks?status=completed")
    assert completed_response.status_code == 200
    completed_tasks = completed_response.json()["tasks"]
    assert [task["gate_id"] for task in completed_tasks] == [gate["gate_id"]]
    assert completed_tasks[0]["status"] == "completed"

    pending_after_decision = client.get("/officer/tasks?status=pending").json()["tasks"]
    assert [task["gate_id"] for task in pending_after_decision] == [
        settlement_run["gate"]["gate_id"]
    ]
    transaction_task = pending_after_decision[0]
    assert transaction_task["title"] == "송금 사전심사"
    assert transaction_task["summary"] == settlement_run["gate"]["summary"]
    exception_state = client.get(f"/cases/{case_id}").json()["state"]
    exception_packet = exception_state["exception_review_packets"][-1]
    assert transaction_task["risk_signals"] == sorted(
        {finding["finding_type"] for finding in exception_packet["findings"]}
    )


def test_officer_tasks_reflect_actual_transaction_packet(tmp_path: Path):
    client = client_for(tmp_path)
    case = create_api_case(client, "student")
    account = create_limited_account(client, case["case_id"])
    deposit(client, account["account_id"], 10_000_000)

    transfer = client.post(
        f"/banking/accounts/{account['account_id']}/transfers",
        json={
            "amount": 8_000_000,
            "currency": "KRW",
            "purpose_id": "housing_deposit",
            "payee_name": "Park Jisoo",
            "expected_payee_name": "Park Jisoo",
            "evidence_document_types": [],
        },
    ).json()

    assert transfer["status"] == "PENDING_REVIEW"

    tasks = client.get("/officer/tasks?status=pending").json()["tasks"]
    assert len(tasks) == 1
    task = tasks[0]
    assert task["gate_type"] == "transaction_exception_review"
    gate = next(
        item
        for item in client.get(f"/cases/{case['case_id']}/gates").json()
        if item["gate_id"] == task["gate_id"]
    )
    assert task["summary"] == gate["summary"]
    # The payee matched, so a fabricated mismatch must not appear; the real
    # rule findings (limit exceeded, missing evidence) must.
    assert "PAYEE_MISMATCH" not in task["risk_signals"]
    assert "LIMIT_EXCEEDED" in task["risk_signals"]
    assert any("exceeds" in reason for reason in task["review_reasons"])


def test_interactive_onboarding_decision_pauses_before_synthetic_transaction(tmp_path: Path):
    client = client_for(tmp_path)
    case = create_api_case(client, "student")
    case_id = case["case_id"]
    upload_student_required_documents(client, case_id)

    run = client.post(f"/cases/{case_id}/run").json()
    assert run["run_status"] == "waiting_human"
    assert run["gate"]["gate_type"] == "onboarding_officer_decision"

    decision = client.post(
        f"/cases/{case_id}/gates/{run['gate']['gate_id']}/decisions?mode=interactive",
        json={
            "decision_type": OfficerDecision.APPROVED_LIMITED_ACCOUNT.value,
            "decision_reason": "Officer approved onboarding for web demo.",
            "reviewed_findings": [],
        },
    )

    assert decision.status_code == 200
    body = decision.json()
    assert body["run_status"] == "paused"
    assert body["next_node"] == "create_settlement_plan"

    gates = client.get(f"/cases/{case_id}/gates").json()
    assert [gate["gate_type"] for gate in gates].count("transaction_exception_review") == 0

    detail = client.get(f"/cases/{case_id}").json()
    state = CaseState.model_validate(detail["state"])
    assert state.limited_account is not None
    assert state.transaction_events == []


def test_interactive_exception_decision_pauses_before_arc_and_resolves_pending_transfer(tmp_path: Path):
    client = client_for(tmp_path)
    case = create_api_case(client, "student")
    case_id = case["case_id"]
    account = create_limited_account(client, case_id)
    deposit(client, account["account_id"], 10_000_000)

    transfer = client.post(
        f"/banking/accounts/{account['account_id']}/transfers",
        json={
            "amount": 8_000_000,
            "currency": "KRW",
            "purpose_id": "housing_deposit",
            "payee_name": "Kim Minho",
            "expected_payee_name": "Park Jisoo",
            "evidence_document_types": [],
        },
    ).json()
    assert transfer["status"] == "PENDING_REVIEW"
    gate_id = transfer["agent_result_json"]["gate"]["gate_id"]

    decision = client.post(
        f"/cases/{case_id}/gates/{gate_id}/decisions?mode=interactive",
        json={
            "decision": ExceptionDecision.APPROVE_EXCEPTION.value,
            "officer_notes": "Officer approved pending transfer for web demo.",
        },
    )

    assert decision.status_code == 200
    body = decision.json()
    assert body["run_status"] == "paused"
    assert body["next_node"] == "receive_arc_document"

    transactions = client.get(f"/banking/accounts/{account['account_id']}/transactions").json()
    pending = next(item for item in transactions if item["transaction_id"] == transfer["transaction_id"])
    assert pending["status"] == "SUCCESS"
    assert pending["agent_review_status"] == "APPROVED_BY_OFFICER"


def test_arc_upload_is_used_for_conversion_gate_in_interactive_flow(tmp_path: Path):
    client = client_for(tmp_path)
    case = create_api_case(client, "student")
    case_id = case["case_id"]
    account = create_limited_account(client, case_id)
    deposit(client, account["account_id"], 10_000_000)
    transfer = client.post(
        f"/banking/accounts/{account['account_id']}/transfers",
        json={
            "amount": 8_000_000,
            "currency": "KRW",
            "purpose_id": "housing_deposit",
            "payee_name": "Kim Minho",
            "expected_payee_name": "Park Jisoo",
            "evidence_document_types": [],
        },
    ).json()
    gate_id = transfer["agent_result_json"]["gate"]["gate_id"]
    decision = client.post(
        f"/cases/{case_id}/gates/{gate_id}/decisions?mode=interactive",
        json={
            "decision": ExceptionDecision.APPROVE_EXCEPTION.value,
            "officer_notes": "Officer approved pending transfer for web demo.",
        },
    ).json()
    assert decision["next_node"] == "receive_arc_document"

    upload = client.post(
        f"/cases/{case_id}/document-files",
        data={"document_type": DocumentType.ARC.value},
        files={"file": ("arc.pdf", b"arc card text\n", "application/pdf")},
    )
    assert upload.status_code == 201
    uploaded_arc_id = upload.json()["document_id"]

    run = client.post(f"/cases/{case_id}/run").json()
    assert run["run_status"] == "waiting_human"
    assert run["gate"]["gate_type"] == "arc_conversion_decision"

    detail = client.get(f"/cases/{case_id}").json()
    state = CaseState.model_validate(detail["state"])
    assert state.arc_document is not None
    assert state.arc_document.document_id == uploaded_arc_id
    assert state.arc_document.document_type == DocumentType.ARC


def test_banking_limited_account_creation_persists_account_and_links_case(tmp_path: Path):
    client = client_for(tmp_path)
    case = create_api_case(client, "student")

    account = create_limited_account(client, case["case_id"])

    assert account["case_id"] == case["case_id"]
    assert account["account_type"] == "limited"
    assert account["status"] == "ACTIVE"
    assert account["balance"] == 0
    assert account["currency"] == "KRW"
    assert account["daily_transfer_limit"] == 3_000_000

    fetched = client.get(f"/banking/accounts/{account['account_id']}")
    assert fetched.status_code == 200
    assert fetched.json()["account_id"] == account["account_id"]

    detail = client.get(f"/cases/{case['case_id']}").json()
    state = CaseState.model_validate(detail["state"])
    assert state.limited_account is not None
    assert state.limited_account.account_id == account["account_id"]


def test_banking_deposit_success_updates_balance_and_records_normal_review(tmp_path: Path):
    client = client_for(tmp_path)
    case = create_api_case(client, "student")
    account = create_limited_account(client, case["case_id"])

    transaction = client.post(
        f"/banking/accounts/{account['account_id']}/deposits",
        json={"amount": 5_000_000, "currency": "KRW", "purpose_id": "living_expense"},
    )

    assert transaction.status_code == 201
    body = transaction.json()
    assert body["status"] == "SUCCESS"
    assert body["agent_review_status"] == "NORMAL"
    assert body["balance_before"] == 0
    assert body["balance_after"] == 5_000_000

    fetched = client.get(f"/banking/accounts/{account['account_id']}").json()
    assert fetched["balance"] == 5_000_000


def test_banking_salary_payer_mismatch_deposit_is_held_for_officer_review(tmp_path: Path):
    client = client_for(tmp_path)
    case = create_api_case(client, "foreign_worker")
    account = create_limited_account(client, case["case_id"])

    response = client.post(
        f"/banking/accounts/{account['account_id']}/deposits",
        json={
            "amount": 2_700_000,
            "currency": "KRW",
            "purpose_id": "salary_receipt",
            "payer_name": "Unknown Payroll Services",
            "expected_payer_name": "JB Mobility",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "PENDING_REVIEW"
    assert body["agent_review_status"] == "REVIEW_REQUIRED"
    assert body["balance_after"] == 0
    assert "SALARY_PAYER_MISMATCH" in body["sandbox_reason_codes"]
    assert "SALARY_PAYER_MISMATCH" in body["agent_result_json"]["risk_signals"]
    gate = body["agent_result_json"]["gate"]
    assert gate["gate_type"] == "transaction_exception_review"
    assert gate["status"] == "pending"

    # The held deposit must not credit the balance before officer review.
    assert client.get(f"/banking/accounts/{account['account_id']}").json()["balance"] == 0


def test_banking_officer_approval_credits_pending_deposit(tmp_path: Path):
    client = client_for(tmp_path)
    case = create_api_case(client, "foreign_worker")
    account = create_limited_account(client, case["case_id"])
    held = client.post(
        f"/banking/accounts/{account['account_id']}/deposits",
        json={
            "amount": 2_700_000,
            "currency": "KRW",
            "purpose_id": "salary_receipt",
            "payer_name": "Unknown Payroll Services",
            "expected_payer_name": "JB Mobility",
        },
    ).json()
    gate = held["agent_result_json"]["gate"]

    decision = client.post(
        f"/cases/{case['case_id']}/gates/{gate['gate_id']}/decisions",
        json={
            "decision": ExceptionDecision.APPROVE_EXCEPTION.value,
            "officer_notes": "Payroll agency relationship confirmed with the employer.",
        },
    )

    assert decision.status_code == 200
    account_after = client.get(f"/banking/accounts/{account['account_id']}").json()
    assert account_after["balance"] == 2_700_000
    transactions = client.get(f"/banking/accounts/{account['account_id']}/transactions").json()
    resolved = next(tx for tx in transactions if tx["transaction_id"] == held["transaction_id"])
    assert resolved["status"] == "SUCCESS"
    assert resolved["agent_review_status"] == "APPROVED_BY_OFFICER"
    assert resolved["balance_after"] == 2_700_000


def test_banking_officer_rejection_fails_pending_deposit_without_crediting(tmp_path: Path):
    client = client_for(tmp_path)
    case = create_api_case(client, "foreign_worker")
    account = create_limited_account(client, case["case_id"])
    held = client.post(
        f"/banking/accounts/{account['account_id']}/deposits",
        json={
            "amount": 2_700_000,
            "currency": "KRW",
            "purpose_id": "salary_receipt",
            "payer_name": "Unknown Payroll Services",
            "expected_payer_name": "JB Mobility",
        },
    ).json()
    gate = held["agent_result_json"]["gate"]

    decision = client.post(
        f"/cases/{case['case_id']}/gates/{gate['gate_id']}/decisions",
        json={
            "decision": ExceptionDecision.REJECT_TRANSACTION.value,
            "officer_notes": "Payer could not be linked to the employer.",
        },
    )

    assert decision.status_code == 200
    account_after = client.get(f"/banking/accounts/{account['account_id']}").json()
    assert account_after["balance"] == 0
    transactions = client.get(f"/banking/accounts/{account['account_id']}/transactions").json()
    rejected = next(tx for tx in transactions if tx["transaction_id"] == held["transaction_id"])
    assert rejected["status"] == "FAILED"
    assert rejected["agent_review_status"] == "REJECTED_BY_OFFICER"
    assert rejected["balance_after"] == 0


def test_banking_normal_tuition_transfer_succeeds_and_deducts_balance(tmp_path: Path):
    client = client_for(tmp_path)
    case = create_api_case(client, "student")
    account = create_limited_account(client, case["case_id"])
    deposit(client, account["account_id"], 5_000_000)

    response = client.post(
        f"/banking/accounts/{account['account_id']}/transfers",
        json={
            "amount": 3_500_000,
            "currency": "KRW",
            "purpose_id": "tuition",
            "payee_name": "Jeonbuk Global University",
            "expected_payee_name": "Jeonbuk Global University",
            "evidence_document_types": ["tuition_invoice", "admission_letter"],
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "SUCCESS"
    assert body["agent_review_status"] == "NORMAL"
    assert body["balance_before"] == 5_000_000
    assert body["balance_after"] == 1_500_000
    assert body["agent_result_json"]["route"] == "transaction_normal"
    assert "policy_assessment" not in body["agent_result_json"]
    assert client.app.state.repository.list_policy_assessments(case["case_id"]) == []
    assert client.app.state.repository.list_policy_retrieval_logs(case["case_id"]) == []

    fetched = client.get(f"/banking/accounts/{account['account_id']}").json()
    assert fetched["balance"] == 1_500_000


def test_banking_risky_housing_transfer_is_pending_and_creates_human_gate(tmp_path: Path):
    client = client_for(tmp_path)
    case = create_api_case(client, "student")
    account = create_limited_account(client, case["case_id"])
    deposit(client, account["account_id"], 10_000_000)

    response = client.post(
        f"/banking/accounts/{account['account_id']}/transfers",
        json={
            "amount": 8_000_000,
            "currency": "KRW",
            "purpose_id": "housing_deposit",
            "payee_name": "Kim Minho",
            "expected_payee_name": "Park Jisoo",
            "evidence_document_types": [],
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "PENDING_REVIEW"
    assert body["agent_review_status"] == "REVIEW_REQUIRED"
    assert body["balance_before"] == 10_000_000
    assert body["balance_after"] == 10_000_000
    assert body["agent_result_json"]["gate"]["gate_type"] == "transaction_exception_review"
    assert body["agent_result_json"]["gate"]["status"] == "pending"
    assert set(body["agent_result_json"]["risk_signals"]).issuperset(
        {"LIMIT_EXCEEDED", "PAYEE_MISMATCH", "MISSING_REQUIRED_EVIDENCE"}
    )
    policy_assessment = body["agent_result_json"]["policy_assessment"]
    assert policy_assessment["assessment_id"]
    assert policy_assessment["summary"]
    assert policy_assessment["policy_ref_ids"] == []
    assert policy_assessment["limitations"]

    gates = client.get(f"/cases/{case['case_id']}/gates").json()
    assert len(gates) == 1
    assert gates[0]["gate_type"] == "transaction_exception_review"
    assert gates[0]["status"] == "pending"

    case_detail = client.get(f"/cases/{case['case_id']}").json()
    state = CaseState.model_validate(case_detail["state"])
    assert state.policy_assessments
    assert state.policy_assessments[-1].assessment_context == "transaction_exception"
    assert state.policy_assessments[-1].transaction_id == body["transaction_id"]
    assert state.policy_assessments[-1].retrieved_policy_refs == []
    assert state.exception_review_packets
    assert state.exception_review_packets[-1].policy_assessment is not None
    assert state.exception_review_packets[-1].policy_assessment.assessment_id == policy_assessment["assessment_id"]
    retrieval_logs = client.app.state.repository.list_policy_retrieval_logs(case["case_id"])
    assert "lease_contract" in retrieval_logs[-1].query
    assert "landlord_account" in retrieval_logs[-1].query


def test_banking_officer_approval_executes_pending_transfer(tmp_path: Path):
    client = client_for(tmp_path)
    case = create_api_case(client, "student")
    account = create_limited_account(client, case["case_id"])
    deposit(client, account["account_id"], 10_000_000)
    transfer = client.post(
        f"/banking/accounts/{account['account_id']}/transfers",
        json={
            "amount": 8_000_000,
            "currency": "KRW",
            "purpose_id": "housing_deposit",
            "payee_name": "Kim Minho",
            "expected_payee_name": "Park Jisoo",
            "evidence_document_types": [],
        },
    ).json()
    gate = transfer["agent_result_json"]["gate"]

    decision = client.post(
        f"/cases/{case['case_id']}/gates/{gate['gate_id']}/decisions",
        json={
            "decision": ExceptionDecision.APPROVE_EXCEPTION.value,
            "officer_notes": "Officer approved this pending transfer.",
        },
    )

    assert decision.status_code == 200
    account_after = client.get(f"/banking/accounts/{account['account_id']}").json()
    assert account_after["balance"] == 2_000_000
    transactions = client.get(f"/banking/accounts/{account['account_id']}/transactions").json()
    pending = next(tx for tx in transactions if tx["transaction_id"] == transfer["transaction_id"])
    assert pending["status"] == "SUCCESS"
    assert pending["agent_review_status"] == "APPROVED_BY_OFFICER"
    assert pending["balance_after"] == 2_000_000


def test_banking_officer_rejection_fails_pending_transfer_without_deducting_balance(tmp_path: Path):
    client = client_for(tmp_path)
    case = create_api_case(client, "student")
    account = create_limited_account(client, case["case_id"])
    deposit(client, account["account_id"], 10_000_000)
    transfer = client.post(
        f"/banking/accounts/{account['account_id']}/transfers",
        json={
            "amount": 8_000_000,
            "currency": "KRW",
            "purpose_id": "housing_deposit",
            "payee_name": "Kim Minho",
            "expected_payee_name": "Park Jisoo",
            "evidence_document_types": [],
        },
    ).json()
    gate = transfer["agent_result_json"]["gate"]

    decision = client.post(
        f"/cases/{case['case_id']}/gates/{gate['gate_id']}/decisions",
        json={
            "decision": ExceptionDecision.REJECT_TRANSACTION.value,
            "officer_notes": "Officer rejected this pending transfer.",
        },
    )

    assert decision.status_code == 200
    account_after = client.get(f"/banking/accounts/{account['account_id']}").json()
    assert account_after["balance"] == 10_000_000
    transactions = client.get(f"/banking/accounts/{account['account_id']}/transactions").json()
    pending = next(tx for tx in transactions if tx["transaction_id"] == transfer["transaction_id"])
    assert pending["status"] == "FAILED"
    assert pending["agent_review_status"] == "REJECTED_BY_OFFICER"
    assert pending["balance_after"] == 10_000_000


def test_banking_transaction_list_returns_agent_results(tmp_path: Path):
    client = client_for(tmp_path)
    case = create_api_case(client, "student")
    account = create_limited_account(client, case["case_id"])
    deposit(client, account["account_id"], 5_000_000)

    response = client.get(f"/banking/accounts/{account['account_id']}/transactions")

    assert response.status_code == 200
    transactions = response.json()
    assert len(transactions) == 1
    assert transactions[0]["transaction_type"] == "DEPOSIT"
    assert transactions[0]["agent_result_json"]["route"] == "transaction_normal"


def test_banking_api_rejects_missing_resources_invalid_amount_and_unsupported_purpose(tmp_path: Path):
    client = client_for(tmp_path)
    missing_case = client.post("/banking/cases/case-missing/limited-account")
    assert missing_case.status_code == 404

    missing_account = client.get("/banking/accounts/account-missing")
    assert missing_account.status_code == 404

    case = create_api_case(client, "student")
    account = create_limited_account(client, case["case_id"])

    invalid_amount = client.post(
        f"/banking/accounts/{account['account_id']}/deposits",
        json={"amount": 0, "currency": "KRW"},
    )
    assert invalid_amount.status_code == 422

    unsupported_purpose = client.post(
        f"/banking/accounts/{account['account_id']}/transfers",
        json={
            "amount": 100_000,
            "currency": "KRW",
            "purpose_id": "unsupported_purpose",
            "payee_name": "Unknown",
        },
    )
    assert unsupported_purpose.status_code == 422

    insufficient = client.post(
        f"/banking/accounts/{account['account_id']}/transfers",
        json={
            "amount": 100_000,
            "currency": "KRW",
            "purpose_id": "tuition",
            "payee_name": "Jeonbuk Global University",
            "expected_payee_name": "Jeonbuk Global University",
            "evidence_document_types": ["tuition_invoice", "admission_letter"],
        },
    )
    assert insufficient.status_code == 409


def test_gate_decision_rejects_client_supplied_decided_by(tmp_path: Path):
    client = client_for(tmp_path)
    case = client.post("/demo/cases/student").json()
    case_id = case["case_id"]
    run = client.post(f"/cases/{case_id}/run").json()
    gate_id = run["gate"]["gate_id"]

    forged = client.post(
        f"/cases/{case_id}/gates/{gate_id}/decisions",
        json={
            "decision_type": OfficerDecision.APPROVED_LIMITED_ACCOUNT.value,
            "decision_reason": "Attempt to forge the audit actor.",
            "decided_by": "someone-else",
        },
    )
    assert forged.status_code == 422

    decision = client.post(
        f"/cases/{case_id}/gates/{gate_id}/decisions",
        json={
            "decision_type": OfficerDecision.APPROVED_LIMITED_ACCOUNT.value,
            "decision_reason": "Officer confirmed the review packet.",
        },
    )
    assert decision.status_code == 200
    resolved = next(
        gate
        for gate in client.get(f"/cases/{case_id}/gates").json()
        if gate["gate_id"] == gate_id
    )
    assert resolved["decision_payload_json"]["decided_by"] == "officer-api"


def test_officer_supplement_decision_pauses_for_customer_uploads(tmp_path: Path):
    client = client_for(tmp_path)
    case = client.post("/demo/cases/student").json()
    case_id = case["case_id"]
    run = client.post(f"/cases/{case_id}/run").json()
    gate_id = run["gate"]["gate_id"]

    decision = client.post(
        f"/cases/{case_id}/gates/{gate_id}/decisions?mode=interactive",
        json={
            "decision_type": OfficerDecision.REQUEST_SUPPLEMENT.value,
            "decision_reason": "거주 증빙 원본 확인이 필요합니다.",
        },
    )

    assert decision.status_code == 200
    body = decision.json()
    # The run pauses before supplement documents are received, so the
    # customer can actually upload them instead of the demo auto-filling.
    assert body["run_status"] == "paused"
    assert body["next_node"] == "receive_supplement_documents"
    assert body["onboarding_status"] == OnboardingStatus.SUPPLEMENT_REQUIRED.value
    resolved = next(
        gate
        for gate in client.get(f"/cases/{case_id}/gates").json()
        if gate["gate_id"] == gate_id
    )
    assert resolved["status"] == "resolved"

    resumed = client.post(f"/cases/{case_id}/run").json()
    assert resumed["run_status"] == "waiting_human"
    assert resumed["gate"]["gate_type"] == "onboarding_officer_decision"
    assert resumed["gate"]["gate_id"] != gate_id


def test_officer_approval_issues_real_limited_account(tmp_path: Path):
    client = client_for(tmp_path)
    case = client.post("/demo/cases/student").json()
    case_id = case["case_id"]
    run = client.post(f"/cases/{case_id}/run").json()
    gate_id = run["gate"]["gate_id"]

    decision = client.post(
        f"/cases/{case_id}/gates/{gate_id}/decisions?mode=interactive",
        json={
            "decision_type": OfficerDecision.APPROVED_LIMITED_ACCOUNT.value,
            "decision_reason": "Officer confirmed the review packet.",
        },
    )
    assert decision.status_code == 200

    state = client.get(f"/cases/{case_id}").json()["state"]
    account_id = state["limited_account"]["account_id"]
    assert state["limited_account"]["status"] == "ACTIVE"
    fetched = client.get(f"/banking/accounts/{account_id}")
    assert fetched.status_code == 200
    assert fetched.json()["case_id"] == case_id

    # A follow-up create call returns the workflow-issued account instead of
    # minting a second account id for the case.
    again = client.post(f"/banking/cases/{case_id}/limited-account")
    assert again.status_code == 201
    assert again.json()["account_id"] == account_id


def test_officer_rejection_decision_terminates_case(tmp_path: Path):
    client = client_for(tmp_path)
    case = client.post("/demo/cases/student").json()
    case_id = case["case_id"]
    run = client.post(f"/cases/{case_id}/run").json()
    gate_id = run["gate"]["gate_id"]

    decision = client.post(
        f"/cases/{case_id}/gates/{gate_id}/decisions?mode=interactive",
        json={
            "decision_type": OfficerDecision.REJECTED.value,
            "decision_reason": "제출 서류의 진위를 확인할 수 없습니다.",
        },
    )

    assert decision.status_code == 200
    body = decision.json()
    assert body["onboarding_status"] == OnboardingStatus.REJECTED.value
    assert body["run_status"] == "completed"
    assert body["gate"] is None


def test_gate_decision_rejects_unknown_mode(tmp_path: Path):
    client = client_for(tmp_path)
    case = client.post("/demo/cases/student").json()
    case_id = case["case_id"]
    run = client.post(f"/cases/{case_id}/run").json()
    gate_id = run["gate"]["gate_id"]

    response = client.post(
        f"/cases/{case_id}/gates/{gate_id}/decisions?mode=manual",
        json={
            "decision_type": OfficerDecision.APPROVED_LIMITED_ACCOUNT.value,
            "decision_reason": "Officer confirmed the review packet.",
        },
    )
    assert response.status_code == 422


class FailingRecoveryReasoningClient(FakeReasoningClient):
    def generate_recovery_explanation(self, *, case_id, risk_signals, actions, playbook):
        raise RuntimeError("llm unavailable")


def test_failed_gate_resume_reopens_gate_for_retry(tmp_path: Path):
    import pytest

    database_url = f"sqlite:///{tmp_path / 'arc_bridge_api.sqlite3'}"
    app = create_app(
        database_url=database_url,
        reasoning_client=FailingRecoveryReasoningClient(),
        document_parser=FakeDocumentParser(),
        upload_storage_root=tmp_path / "storage" / "uploads",
    )
    client = TestClient(app)
    case = client.post("/demo/cases/student").json()
    case_id = case["case_id"]
    run = client.post(f"/cases/{case_id}/run").json()
    gate_id = run["gate"]["gate_id"]

    with pytest.raises(RuntimeError):
        client.post(
            f"/cases/{case_id}/gates/{gate_id}/decisions",
            json={
                "decision_type": OfficerDecision.APPROVED_LIMITED_ACCOUNT.value,
                "decision_reason": "Officer confirmed the review packet.",
            },
        )

    gates = client.get(f"/cases/{case_id}/gates").json()
    reopened = next(gate for gate in gates if gate["gate_id"] == gate_id)
    assert reopened["status"] == "pending"
    assert reopened["decision_payload_json"] is None
    detail = client.get(f"/cases/{case_id}").json()
    assert detail["run_status"] == "failed"
    # A failed resume records the failed node so a retry restarts there
    # instead of replaying nodes that already committed.
    assert detail["current_node"] == detail["next_node"] == "generate_recovery_action"


class FlakyRecoveryReasoningClient(FakeReasoningClient):
    def __init__(self):
        self.failures_remaining = 1

    def generate_recovery_explanation(self, *, case_id, risk_signals, actions, playbook):
        if self.failures_remaining > 0:
            self.failures_remaining -= 1
            raise RuntimeError("llm unavailable")
        return super().generate_recovery_explanation(
            case_id=case_id,
            risk_signals=risk_signals,
            actions=actions,
            playbook=playbook,
        )


def test_reopened_gate_retry_resumes_from_failed_node_without_replaying(tmp_path: Path):
    import pytest

    database_url = f"sqlite:///{tmp_path / 'arc_bridge_api.sqlite3'}"
    app = create_app(
        database_url=database_url,
        reasoning_client=FlakyRecoveryReasoningClient(),
        document_parser=FakeDocumentParser(),
        upload_storage_root=tmp_path / "storage" / "uploads",
    )
    client = TestClient(app)
    case = client.post("/demo/cases/student").json()
    case_id = case["case_id"]
    run = client.post(f"/cases/{case_id}/run").json()
    gate_id = run["gate"]["gate_id"]
    decision_body = {
        "decision_type": OfficerDecision.APPROVED_LIMITED_ACCOUNT.value,
        "decision_reason": "Officer confirmed the review packet.",
    }

    with pytest.raises(RuntimeError):
        client.post(f"/cases/{case_id}/gates/{gate_id}/decisions", json=decision_body)

    failed_state = client.get(f"/cases/{case_id}").json()["state"]
    account_id_after_failure = failed_state["limited_account"]["account_id"]
    events_after_failure = len(failed_state["transaction_events"])

    # Running the case while the reopened gate is pending must not restart
    # the workflow from the beginning.
    blocked_run = client.post(f"/cases/{case_id}/run").json()
    assert blocked_run["gate"]["gate_id"] == gate_id
    blocked_state = client.get(f"/cases/{case_id}").json()["state"]
    assert blocked_state["limited_account"]["account_id"] == account_id_after_failure

    retry = client.post(f"/cases/{case_id}/gates/{gate_id}/decisions", json=decision_body)
    assert retry.status_code == 200

    detail = client.get(f"/cases/{case_id}").json()
    state = detail["state"]
    # The retry resumed at the failed node: the mock limited account was not
    # re-issued and the committed transaction events were not appended again.
    assert state["limited_account"]["account_id"] == account_id_after_failure
    assert len(state["transaction_events"]) == events_after_failure
    resolved = next(
        gate
        for gate in client.get(f"/cases/{case_id}/gates").json()
        if gate["gate_id"] == gate_id
    )
    assert resolved["status"] == "resolved"


def test_case_never_holds_two_pending_gates(tmp_path: Path):
    client = client_for(tmp_path)
    case = client.post("/demo/cases/student").json()
    case_id = case["case_id"]
    client.post(f"/cases/{case_id}/run")

    repository = client.app.state.repository
    first = repository.pending_gate(case_id=case_id)
    duplicate = repository.create_gate(
        case_id=case_id,
        gate_type="transaction_exception_review",
        source_node="wait_for_exception_review",
        resume_node="apply_exception_decision",
        source_packet_id=None,
        summary="duplicate attempt",
    )

    assert duplicate.gate_id == first.gate_id
    pending = [
        gate
        for gate in client.get(f"/cases/{case_id}/gates").json()
        if gate["status"] == "pending"
    ]
    assert len(pending) == 1
