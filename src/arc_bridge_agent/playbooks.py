from __future__ import annotations

from functools import lru_cache
from importlib import resources
from typing import Any

import yaml

from arc_bridge_agent.schemas import (
    AmountRange,
    DocumentType,
    PlaybookConfig,
    RequiredDocument,
    SettlementModeConfig,
    TransactionPurposeConfig,
)


def _document_type(value: str | DocumentType) -> DocumentType:
    return value if isinstance(value, DocumentType) else DocumentType(value)


def _build_config(data: dict[str, Any]) -> PlaybookConfig:
    required_documents = [
        RequiredDocument(
            document_type=_document_type(item["document_type"] if isinstance(item, dict) else item),
            purpose=item.get("purpose", "general") if isinstance(item, dict) else "general",
            required=item.get("required", True) if isinstance(item, dict) else True,
        )
        for item in data.get("required_documents", [])
    ]
    settlement_payload = data.get("settlement_mode", {})
    raw_transaction_purposes = settlement_payload.get(
        "transaction_purposes",
        data.get("transaction_purposes", {}),
    )
    transaction_purposes = {
        purpose: _build_transaction_purpose(purpose, payload)
        for purpose, payload in raw_transaction_purposes.items()
    }
    settlement_mode = SettlementModeConfig(
        duration_weeks=settlement_payload.get("duration_weeks", 8),
        transaction_purposes=transaction_purposes,
    )
    return PlaybookConfig(
        playbook_id=data["playbook_id"],
        version=str(data["version"]),
        display_name=data["display_name"],
        candidate_conditions=data.get("candidate_conditions", {}),
        accepted_visa_types=data.get("accepted_visa_types", []),
        required_documents=required_documents,
        field_extraction=data.get("field_extraction", {}),
        primary_transaction_purposes=data.get("primary_transaction_purposes", []),
        settlement_mode=settlement_mode,
        transaction_purposes=transaction_purposes,
        key_risk_signals=data.get("key_risk_signals", []),
        default_recovery_actions=data.get("default_recovery_actions", []),
        allowed_action_set=data.get("allowed_action_set", []),
        officer_checkpoints=data.get("officer_checkpoints", []),
    )


def _build_transaction_purpose(purpose: str, payload: dict[str, Any]) -> TransactionPurposeConfig:
    amount_payload = payload.get("expected_amount_range", {})
    return TransactionPurposeConfig(
        purpose_id=payload.get("purpose_id", purpose),
        display_name=payload.get("display_name", purpose),
        expected_week=int(payload.get("expected_week", 1)),
        expected_amount_range=AmountRange(
            min=int(amount_payload.get("min", 0)),
            max=int(amount_payload.get("max", 0)),
            currency=amount_payload.get("currency", "KRW"),
        ),
        required_evidence=[_document_type(value) for value in payload.get("required_evidence", [])],
        allowed_payees=payload.get("allowed_payees", {}),
        daily_limit_override=payload.get("daily_limit_override"),
        risk_signals=payload.get("risk_signals", []),
        recovery_actions=payload.get("recovery_actions", []),
        human_gate_triggers=payload.get("human_gate_triggers", []),
    )


@lru_cache(maxsize=16)
def load_playbook(playbook_id: str) -> PlaybookConfig:
    package = resources.files("arc_bridge_agent.playbook_configs")
    path = package.joinpath(f"{playbook_id}.yaml")
    if not path.is_file():
        raise ValueError(f"Unknown playbook: {playbook_id}")
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return _build_config(data)


def load_all_playbooks() -> list[PlaybookConfig]:
    return [load_playbook("student"), load_playbook("foreign_worker")]
