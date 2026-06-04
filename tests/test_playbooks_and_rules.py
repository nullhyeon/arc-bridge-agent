from arc_bridge_agent.playbooks import load_playbook
from arc_bridge_agent.rules import RuleEngine
from arc_bridge_agent.schemas import DocumentType, ExtractedField, ParsedDocument, RouteKey


def field(document_type: DocumentType, name: str, value: str) -> ExtractedField:
    return ExtractedField(
        document_id=f"{document_type.value}-1",
        document_type=document_type,
        field_name=name,
        value=value,
        confidence=0.98,
        evidence_ref=f"{document_type.value}:{name}",
    )


def test_student_playbook_validates_missing_residence_and_name_order_mismatch():
    playbook = load_playbook("student")
    docs = [
        ParsedDocument(
            document_id="passport-1",
            document_type=DocumentType.PASSPORT,
            fields=[
                field(DocumentType.PASSPORT, "full_name", "ZHANG WEI"),
                field(DocumentType.PASSPORT, "birth_date", "2001-03-15"),
            ],
        ),
        ParsedDocument(
            document_id="visa-1",
            document_type=DocumentType.VISA,
            fields=[
                field(DocumentType.VISA, "full_name", "ZHANG WEI"),
                field(DocumentType.VISA, "visa_type", "D-2"),
            ],
        ),
        ParsedDocument(
            document_id="admission-1",
            document_type=DocumentType.ADMISSION_LETTER,
            fields=[
                field(DocumentType.ADMISSION_LETTER, "student_name", "WEI ZHANG"),
                field(DocumentType.ADMISSION_LETTER, "school_name", "Jeonbuk Global University"),
            ],
        ),
        ParsedDocument(
            document_id="tuition-1",
            document_type=DocumentType.TUITION_INVOICE,
            fields=[field(DocumentType.TUITION_INVOICE, "amount", "3500000")],
        ),
    ]

    findings = RuleEngine().validate_documents(playbook, docs)

    finding_types = {finding.finding_type for finding in findings}
    assert "MISSING_REQUIRED_DOCUMENT" in finding_types
    assert "NAME_MISMATCH" in finding_types
    assert any(f.requires_officer_review for f in findings if f.finding_type == "NAME_MISMATCH")


def test_worker_playbook_accepts_worker_visa_and_detects_missing_workplace_confirmation():
    playbook = load_playbook("foreign_worker")
    docs = [
        ParsedDocument(
            document_id="passport-1",
            document_type=DocumentType.PASSPORT,
            fields=[field(DocumentType.PASSPORT, "full_name", "Maria Santos")],
        ),
        ParsedDocument(
            document_id="visa-1",
            document_type=DocumentType.VISA,
            fields=[field(DocumentType.VISA, "visa_type", "E-7")],
        ),
        ParsedDocument(
            document_id="employment-1",
            document_type=DocumentType.EMPLOYMENT_CONTRACT,
            fields=[field(DocumentType.EMPLOYMENT_CONTRACT, "employer_name", "JB Mobility")],
        ),
        ParsedDocument(
            document_id="residence-1",
            document_type=DocumentType.RESIDENCE_PROOF,
            fields=[field(DocumentType.RESIDENCE_PROOF, "address", "Jeonju")],
        ),
    ]

    findings = RuleEngine().validate_documents(playbook, docs)

    assert any(f.finding_type == "MISSING_REQUIRED_DOCUMENT" for f in findings)
    assert not any(f.finding_type == "VISA_TYPE_MISMATCH" for f in findings)


def test_transaction_exception_is_rule_based_and_restricted_to_allowed_actions():
    playbook = load_playbook("student")
    event = {
        "transaction_id": "tx-1",
        "purpose": "housing_deposit",
        "amount": 8_000_000,
        "limit": 3_000_000,
        "recipient_name": "Kim Minho",
        "expected_recipient_name": "Park Jisoo",
        "evidence_document_types": [],
    }

    result = RuleEngine().classify_transaction_exception(playbook, event)

    assert {"LIMIT_EXCEEDED", "PAYEE_MISMATCH", "MISSING_REQUIRED_EVIDENCE"} <= set(result.risk_signals)
    assert result.default_route == RouteKey.OFFICER_REVIEW_REQUIRED
    assert set(result.recommended_actions) <= set(playbook.allowed_action_set)
    assert "officer_review" in result.recommended_actions
