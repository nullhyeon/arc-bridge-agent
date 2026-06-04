import json

from arc_bridge_agent import demo
from arc_bridge_agent.config import AppConfig
from arc_bridge_agent.schemas import (
    ApplicantSummary,
    CaseState,
    ConversionDecision,
    ConversionDecisionRecord,
    OnboardingStatus,
)


def test_cli_accepts_positional_playbook_and_prints_summary(monkeypatch, capsys):
    def fake_run_demo_case(playbook_id, **kwargs):
        return CaseState(
            case_id=f"case-{playbook_id}",
            applicant=ApplicantSummary(full_name="Demo User", self_declared_purpose="study"),
            selected_playbook=playbook_id,
            onboarding_status=OnboardingStatus.COMPLETED,
            conversion_decision=ConversionDecisionRecord(
                decision_id="conversion-1",
                case_id=f"case-{playbook_id}",
                decision=ConversionDecision.APPROVED_CONVERSION,
                decision_reason="fixture",
            ),
        )

    monkeypatch.setattr(demo, "run_demo_case", fake_run_demo_case)
    monkeypatch.setattr(
        demo.AppConfig,
        "from_env",
        lambda: AppConfig(
            openai_api_key="test-key",
            openai_model="test-model",
            llama_cloud_api_key="test-llama-key",
        ),
    )

    demo.main(["student"])

    output = json.loads(capsys.readouterr().out)
    assert output[0]["playbook"] == "student"
    assert output[0]["status"] == "COMPLETED"
