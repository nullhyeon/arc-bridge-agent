import pytest

from arc_bridge_agent.config import AppConfig
from arc_bridge_agent.llm import EvidenceReasoningClient
from arc_bridge_agent.parsers import LlamaParseDocumentParser
from arc_bridge_agent.playbooks import load_playbook
from arc_bridge_agent.schemas import ValidationFinding


def test_required_external_api_configuration_is_loaded_from_environment():
    config = AppConfig.from_env()

    assert config.openai_api_key
    assert config.openai_model
    assert config.llama_cloud_api_key


def test_openai_llm_classifies_user_transaction_intent_with_real_api():
    config = AppConfig.from_env()
    playbook = load_playbook("student")
    client = EvidenceReasoningClient(config)

    result = client.classify_transaction_intent(
        text="I need to send my dormitory deposit to the landlord this week.",
        playbook=playbook,
    )

    assert result.intent in playbook.primary_transaction_purposes
    assert result.confidence > 0


def test_openai_llm_generates_guarded_supplement_request_with_real_api():
    config = AppConfig.from_env()
    playbook = load_playbook("student")
    client = EvidenceReasoningClient(config)
    finding = ValidationFinding(
        finding_type="MISSING_REQUIRED_DOCUMENT",
        severity="high",
        message="residence_proof is missing",
        rule_id="required_documents_present",
        rule_version="1.0.0",
        affected_documents=[],
        affected_fields=[],
        evidence_refs=[],
        recommended_action="request_residence_proof",
        requires_officer_review=False,
    )

    message = client.generate_supplement_request(
        findings=[finding],
        playbook=playbook,
        customer_language="English",
    )

    assert "approved" not in message.lower()
    assert "residence" in message.lower() or "address" in message.lower()


@pytest.mark.parametrize("sample_text", ["Passport Name: Zhang Wei\nVisa Type: D-2\n"])
def test_llama_parse_adapter_parses_simple_text_file_with_real_api(tmp_path, sample_text: str):
    config = AppConfig.from_env()
    parser = LlamaParseDocumentParser(config)
    path = tmp_path / "passport_sample.txt"
    path.write_text(sample_text, encoding="utf-8")

    assert parser.config.llama_cloud_api_key
    assert parser.parser_name == "llama_parse"
    parsed = parser.parse_document(path, document_type="passport")
    assert parsed.document_type == "passport"
    assert parsed.raw_text_ref
