from __future__ import annotations

from functools import lru_cache
from importlib import resources
from typing import Any

import yaml

from arc_bridge_agent.schemas import (
    DocumentType,
    PlaybookConfig,
    RequiredDocument,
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
    transaction_purposes = {
        purpose: TransactionPurposeConfig(
            display_name=payload.get("display_name", purpose),
            required_evidence=[_document_type(value) for value in payload.get("required_evidence", [])],
            risk_signals=payload.get("risk_signals", []),
            recovery_actions=payload.get("recovery_actions", []),
        )
        for purpose, payload in data.get("transaction_purposes", {}).items()
    }
    return PlaybookConfig(
        playbook_id=data["playbook_id"],
        version=str(data["version"]),
        display_name=data["display_name"],
        candidate_conditions=data.get("candidate_conditions", {}),
        accepted_visa_types=data.get("accepted_visa_types", []),
        required_documents=required_documents,
        field_extraction=data.get("field_extraction", {}),
        primary_transaction_purposes=data.get("primary_transaction_purposes", []),
        transaction_purposes=transaction_purposes,
        key_risk_signals=data.get("key_risk_signals", []),
        default_recovery_actions=data.get("default_recovery_actions", []),
        allowed_action_set=data.get("allowed_action_set", []),
        officer_checkpoints=data.get("officer_checkpoints", []),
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

