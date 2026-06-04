from __future__ import annotations

from arc_bridge_agent.schemas import (
    ApplicantSummary,
    DocumentType,
    ExtractedField,
    ParsedDocument,
)


def sample_applicant(playbook_id: str) -> ApplicantSummary:
    if playbook_id == "student":
        return ApplicantSummary(
            full_name="Zhang Wei",
            birth_date="2001-03-15",
            nationality="China",
            arrival_date="2026-06-01",
            self_declared_purpose="study",
            requested_financial_tasks=["limited_account", "housing_deposit", "tuition"],
        )
    return ApplicantSummary(
        full_name="Maria Santos",
        birth_date="1995-11-02",
        nationality="Philippines",
        arrival_date="2026-06-01",
        self_declared_purpose="work",
        requested_financial_tasks=["limited_account", "salary_receipt", "monthly_rent"],
    )


def sample_documents(playbook_id: str) -> list[ParsedDocument]:
    if playbook_id == "student":
        return [
            _doc(
                "passport-1",
                DocumentType.PASSPORT,
                {"full_name": "ZHANG WEI", "birth_date": "2001-03-15"},
            ),
            _doc(
                "visa-1",
                DocumentType.VISA,
                {"full_name": "ZHANG WEI", "visa_type": "D-2"},
            ),
            _doc(
                "admission-1",
                DocumentType.ADMISSION_LETTER,
                {"student_name": "WEI ZHANG", "school_name": "Jeonbuk Global University"},
            ),
            _doc(
                "tuition-1",
                DocumentType.TUITION_INVOICE,
                {"student_name": "WEI ZHANG", "amount": "3500000"},
            ),
        ]
    return [
        _doc(
            "passport-1",
            DocumentType.PASSPORT,
            {"full_name": "Maria Santos", "birth_date": "1995-11-02"},
        ),
        _doc(
            "visa-1",
            DocumentType.VISA,
            {"full_name": "Maria Santos", "visa_type": "E-7"},
        ),
        _doc(
            "employment-1",
            DocumentType.EMPLOYMENT_CONTRACT,
            {"employee_name": "Maria Santos", "employer_name": "JB Mobility"},
        ),
        _doc(
            "residence-1",
            DocumentType.RESIDENCE_PROOF,
            {"resident_name": "Maria Santos", "address": "Jeonju"},
        ),
    ]


def _doc(document_id: str, document_type: DocumentType, values: dict[str, str]) -> ParsedDocument:
    return ParsedDocument(
        document_id=document_id,
        document_type=document_type,
        fields=[
            ExtractedField(
                document_id=document_id,
                document_type=document_type,
                field_name=name,
                value=value,
                confidence=0.95,
                evidence_ref=f"{document_id}:{name}",
            )
            for name, value in values.items()
        ],
    )

