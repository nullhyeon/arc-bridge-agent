from arc_bridge_agent.config import AppConfig
from arc_bridge_agent.llm import EvidenceReasoningClient
from arc_bridge_agent.playbooks import load_playbook
from arc_bridge_agent.schemas import (
    DocumentFieldExtractionDraft,
    DocumentType,
    EvidenceComparisonDraft,
    ExtractedField,
    OfficerReviewSummaryDraft,
    RecoveryActionDraft,
    SupplementRequestDraft,
    ValidationFinding,
)


def test_llm_output_models_validate_common_contract_fields():
    field = ExtractedField(
        document_id="passport-1",
        document_type=DocumentType.PASSPORT,
        field_name="full_name",
        value="ZHANG WEI",
        confidence=0.9,
        evidence_ref="passport-1:full_name",
    )

    outputs = [
        DocumentFieldExtractionDraft(
            case_id="case-1",
            model="test-model",
            confidence=0.8,
            rationale="field candidates extracted from text",
            source_refs=["passport-1"],
            document_id="passport-1",
            document_type=DocumentType.PASSPORT,
            field_candidates=[field],
        ),
        EvidenceComparisonDraft(
            case_id="case-1",
            model="test-model",
            confidence=0.7,
            rationale="same tokens with different order",
            source_refs=["passport-1", "admission-1"],
            comparison_type="name_order",
            explanation="Names contain the same tokens in a different order.",
            matched=False,
            requires_officer_review=True,
        ),
        SupplementRequestDraft(
            case_id="case-1",
            model="test-model",
            confidence=0.9,
            rationale="residence proof is missing",
            source_refs=["finding-1"],
            message="Please submit a residence proof document for officer review.",
            requested_documents=[DocumentType.RESIDENCE_PROOF],
            related_findings=["finding-1"],
        ),
        OfficerReviewSummaryDraft(
            case_id="case-1",
            model="test-model",
            confidence=0.8,
            rationale="summary based on rule findings",
            source_refs=["finding-1"],
            summary="Residence proof is missing and the name order needs review.",
            officer_checkpoints=["verify_name_order_difference"],
            finding_ids=["finding-1"],
        ),
        RecoveryActionDraft(
            case_id="case-1",
            model="test-model",
            confidence=0.8,
            rationale="recovery actions come from the allowed action set",
            source_refs=["student-tx-housing-001"],
            explanation="Officer review is needed before the transaction can proceed.",
            actions=["officer_review"],
            risk_signals=["LIMIT_EXCEEDED"],
        ),
    ]

    for output in outputs:
        assert output.output_id
        assert output.prompt_version
        assert output.prohibited_decision_claims == []


def test_llm_client_uses_bounded_openai_timeout():
    client = EvidenceReasoningClient(
        AppConfig(
            openai_api_key="test-key",
            openai_model="test-model",
            llama_cloud_api_key="test-llama-key",
        )
    )

    timeout = client.client.timeout
    read_timeout = timeout.read if hasattr(timeout, "read") else float(timeout)

    assert read_timeout <= 45


def test_llm_guardrail_records_prohibited_financial_decision_claims():
    draft = RecoveryActionDraft(
        case_id="case-1",
        model="test-model",
        confidence=0.4,
        rationale="bad draft used to test guardrails",
        source_refs=["tx-1"],
        explanation="The transaction is allowed and the account will be opened.",
        actions=["officer_review"],
        risk_signals=["LIMIT_EXCEEDED"],
    )

    assert "transaction is allowed" in draft.prohibited_decision_claims
    assert "account will be opened" in draft.prohibited_decision_claims


def test_llm_client_returns_structured_supplement_request(monkeypatch):
    playbook = load_playbook("student")
    finding = ValidationFinding(
        finding_id="finding-1",
        finding_type="MISSING_REQUIRED_DOCUMENT",
        severity="high",
        message="residence_proof is missing",
        rule_id="required_documents_present",
        rule_version="1.0.0",
        affected_documents=["residence_proof"],
        recommended_action="request_residence_proof",
    )
    client = EvidenceReasoningClient(
        AppConfig(
            openai_api_key="test-key",
            openai_model="test-model",
            llama_cloud_api_key="test-llama-key",
        )
    )
    monkeypatch.setattr(
        client,
        "_generate_json",
        lambda prompt: {
            "message": "Please submit residence proof for officer review.",
            "requested_documents": ["residence_proof"],
            "related_findings": ["finding-1"],
            "confidence": 0.9,
            "rationale": "The rule finding shows missing residence proof.",
            "source_refs": ["finding-1"],
        },
    )

    draft = client.generate_supplement_request(
        case_id="case-1",
        findings=[finding],
        playbook=playbook,
        customer_language="English",
    )

    assert isinstance(draft, SupplementRequestDraft)
    assert draft.case_id == "case-1"
    assert draft.model == "test-model"
    assert draft.requested_documents == [DocumentType.RESIDENCE_PROOF]
    assert draft.prohibited_decision_claims == []


def test_llm_client_sanitizes_prohibited_decision_claims(monkeypatch):
    playbook = load_playbook("student")
    finding = ValidationFinding(
        finding_id="finding-1",
        finding_type="MISSING_REQUIRED_DOCUMENT",
        severity="high",
        message="residence_proof is missing",
        rule_id="required_documents_present",
        rule_version="1.0.0",
        affected_documents=["residence_proof"],
        recommended_action="request_residence_proof",
    )
    client = EvidenceReasoningClient(
        AppConfig(
            openai_api_key="test-key",
            openai_model="test-model",
            llama_cloud_api_key="test-llama-key",
        )
    )
    monkeypatch.setattr(
        client,
        "_generate_json",
        lambda prompt: {
            "message": "Your account is approved after this document is submitted.",
            "requested_documents": ["residence_proof"],
            "related_findings": ["finding-1"],
            "confidence": 0.9,
            "rationale": "bad draft used to test client guardrails",
            "source_refs": ["finding-1"],
        },
    )

    draft = client.generate_supplement_request(
        case_id="case-1",
        findings=[finding],
        playbook=playbook,
        customer_language="English",
    )

    assert "approved" in draft.prohibited_decision_claims
    assert "approved" not in draft.message.lower()
    assert draft.message == "Additional information is required for bank officer review."


def test_llm_client_normalizes_document_objects_from_model(monkeypatch):
    playbook = load_playbook("student")
    finding = ValidationFinding(
        finding_id="finding-1",
        finding_type="MISSING_REQUIRED_DOCUMENT",
        severity="high",
        message="residence_proof is missing",
        rule_id="required_documents_present",
        rule_version="1.0.0",
        affected_documents=["residence_proof"],
        recommended_action="request_residence_proof",
    )
    client = EvidenceReasoningClient(
        AppConfig(
            openai_api_key="test-key",
            openai_model="test-model",
            llama_cloud_api_key="test-llama-key",
        )
    )
    monkeypatch.setattr(
        client,
        "_generate_json",
        lambda prompt: {
            "message": "Please submit residence proof for officer review.",
            "requested_documents": [
                {
                    "document_type": "residence_proof",
                    "document_name": "Residence proof",
                    "requirement": "Must show the current address",
                }
            ],
            "related_findings": ["finding-1"],
            "confidence": 0.9,
            "rationale": "The rule finding shows missing residence proof.",
            "source_refs": ["finding-1"],
        },
    )

    draft = client.generate_supplement_request(
        case_id="case-1",
        findings=[finding],
        playbook=playbook,
        customer_language="English",
    )

    assert draft.requested_documents == [DocumentType.RESIDENCE_PROOF]


def test_llm_client_normalizes_ref_objects_from_model(monkeypatch):
    playbook = load_playbook("student")
    finding = ValidationFinding(
        finding_id="finding-1",
        finding_type="MISSING_REQUIRED_DOCUMENT",
        severity="high",
        message="residence_proof is missing",
        rule_id="required_documents_present",
        rule_version="1.0.0",
        affected_documents=["residence_proof"],
        recommended_action="request_residence_proof",
    )
    client = EvidenceReasoningClient(
        AppConfig(
            openai_api_key="test-key",
            openai_model="test-model",
            llama_cloud_api_key="test-llama-key",
        )
    )
    monkeypatch.setattr(
        client,
        "_generate_json",
        lambda prompt: {
            "message": "Please submit residence proof for officer review.",
            "requested_documents": ["residence_proof"],
            "related_findings": [
                {
                    "finding_id": "finding-1",
                    "finding_type": "MISSING_REQUIRED_DOCUMENT",
                }
            ],
            "confidence": 0.9,
            "rationale": "The rule finding shows missing residence proof.",
            "source_refs": [{"finding_id": "finding-1"}],
        },
    )

    draft = client.generate_supplement_request(
        case_id="case-1",
        findings=[finding],
        playbook=playbook,
        customer_language="English",
    )

    assert draft.source_refs == ["finding-1"]
    assert draft.related_findings == ["finding-1"]


def test_llm_client_normalizes_textual_confidence_from_model(monkeypatch):
    playbook = load_playbook("foreign_worker")
    finding = ValidationFinding(
        finding_id="finding-1",
        finding_type="EMPLOYMENT_EVIDENCE_MISSING",
        severity="high",
        message="workplace confirmation is missing",
        rule_id="workplace_confirmation_present",
        rule_version="1.0.0",
        affected_documents=["workplace_confirmation"],
        recommended_action="request_workplace_confirmation",
    )
    client = EvidenceReasoningClient(
        AppConfig(
            openai_api_key="test-key",
            openai_model="test-model",
            llama_cloud_api_key="test-llama-key",
        )
    )
    monkeypatch.setattr(
        client,
        "_generate_json",
        lambda prompt: {
            "summary": "The officer should review the employment evidence.",
            "officer_checkpoints": ["verify_workplace_confirmation"],
            "finding_ids": ["finding-1"],
            "confidence": "low",
            "rationale": "The model expressed confidence as a label.",
            "source_refs": ["finding-1"],
        },
    )

    draft = client.generate_officer_summary(
        case_id="case-1",
        findings=[finding],
        playbook=playbook,
    )

    assert isinstance(draft, OfficerReviewSummaryDraft)
    assert draft.confidence == 0.3


def test_llm_client_normalizes_recovery_action_objects_from_model(monkeypatch):
    playbook = load_playbook("student")
    client = EvidenceReasoningClient(
        AppConfig(
            openai_api_key="test-key",
            openai_model="test-model",
            llama_cloud_api_key="test-llama-key",
        )
    )
    monkeypatch.setattr(
        client,
        "_generate_json",
        lambda prompt: {
            "explanation": "Officer review is needed for the transaction exception.",
            "actions": [
                {"action": "verify_recipient"},
                {"value": "officer_review"},
                {"action": "not_allowed_action"},
            ],
            "risk_signals": [{"value": "PAYEE_MISMATCH"}],
            "confidence": 0.9,
            "rationale": "The rule result includes a payee mismatch.",
            "source_refs": [{"event_id": "student-tx-housing-001"}],
        },
    )

    draft = client.generate_recovery_explanation(
        case_id="case-1",
        risk_signals=["PAYEE_MISMATCH"],
        actions=["verify_recipient", "officer_review"],
        playbook=playbook,
    )

    assert draft.actions == ["verify_recipient", "officer_review"]
    assert draft.risk_signals == ["PAYEE_MISMATCH"]
    assert draft.source_refs == ["student-tx-housing-001"]


def test_generate_json_retries_once_on_malformed_output(monkeypatch):
    import pytest

    from arc_bridge_agent.llm import LLMOutputFormatError

    client = EvidenceReasoningClient(
        AppConfig(
            openai_api_key="test-key",
            openai_model="test-model",
            llama_cloud_api_key="test-llama-key",
        )
    )
    responses = iter(["not json at all", '{"intent": "tuition"}'])
    monkeypatch.setattr(client, "_generate_text", lambda prompt: next(responses))

    assert client._generate_json("prompt") == {"intent": "tuition"}

    always_bad = iter(["still not json", "also not json"])
    monkeypatch.setattr(client, "_generate_text", lambda prompt: next(always_bad))
    with pytest.raises(LLMOutputFormatError):
        client._generate_json("prompt")
