from __future__ import annotations

from collections.abc import Mapping

from arc_bridge_agent.schemas import (
    DocumentType,
    ParsedDocument,
    PlaybookConfig,
    TransactionExceptionResult,
    ValidationFinding,
)

RULE_VERSION = "1.0.0"


class RuleEngine:
    def validate_documents(
        self,
        playbook: PlaybookConfig,
        documents: list[ParsedDocument],
    ) -> list[ValidationFinding]:
        findings: list[ValidationFinding] = []
        submitted_types = {doc.document_type for doc in documents}
        required_types = {doc.document_type for doc in playbook.required_documents if doc.required}

        for missing in sorted(required_types - submitted_types, key=lambda item: item.value):
            findings.append(
                ValidationFinding(
                    finding_type="MISSING_REQUIRED_DOCUMENT",
                    severity="high",
                    message=f"Required document is missing: {missing.value}",
                    rule_id="required_documents_present",
                    rule_version=RULE_VERSION,
                    affected_documents=[missing.value],
                    recommended_action=self._missing_document_action(playbook, missing),
                    requires_officer_review=False,
                )
            )

        visa_doc = self._first_document(documents, DocumentType.VISA)
        visa_type = visa_doc.field_value("visa_type") if visa_doc else None
        if visa_type and visa_type not in playbook.accepted_visa_types:
            findings.append(
                ValidationFinding(
                    finding_type="VISA_TYPE_MISMATCH",
                    severity="high",
                    message=f"Visa type {visa_type} is not accepted for {playbook.playbook_id}",
                    rule_id="visa_type_allowed",
                    rule_version=RULE_VERSION,
                    affected_documents=[visa_doc.document_id],
                    affected_fields=["visa.visa_type"],
                    evidence_refs=self._field_refs(visa_doc, "visa_type"),
                    recommended_action="officer_review",
                    requires_officer_review=True,
                )
            )

        name_values = self._collect_name_values(documents)
        if len({self._canonical_name(value) for _, value in name_values}) > 1:
            findings.append(
                ValidationFinding(
                    finding_type="NAME_MISMATCH",
                    severity="medium",
                    message="Submitted documents contain different name order or spelling.",
                    rule_id="name_consistency",
                    rule_version=RULE_VERSION,
                    affected_documents=[doc_id for doc_id, _ in name_values],
                    affected_fields=["full_name", "student_name", "employee_name"],
                    evidence_refs=[f"{doc_id}:name" for doc_id, _ in name_values],
                    recommended_action="request_name_difference_explanation",
                    requires_officer_review=True,
                )
            )
        elif self._has_name_order_difference(name_values):
            findings.append(
                ValidationFinding(
                    finding_type="NAME_MISMATCH",
                    severity="medium",
                    message="Name tokens match but appear in a different order.",
                    rule_id="name_consistency",
                    rule_version=RULE_VERSION,
                    affected_documents=[doc_id for doc_id, _ in name_values],
                    affected_fields=["full_name", "student_name", "employee_name"],
                    evidence_refs=[f"{doc_id}:name" for doc_id, _ in name_values],
                    recommended_action="request_name_difference_explanation",
                    requires_officer_review=True,
                )
            )

        return findings

    def classify_transaction_exception(
        self,
        playbook: PlaybookConfig,
        event: Mapping[str, object],
    ) -> TransactionExceptionResult:
        purpose = str(event["purpose"])
        transaction_id = str(event["transaction_id"])
        purpose_config = playbook.transaction_purposes.get(purpose)
        risk_signals: list[str] = []
        actions: list[str] = []

        amount = int(event.get("amount", 0) or 0)
        limit = int(event.get("limit", 0) or 0)
        if limit and amount > limit:
            risk_signals.append("LIMIT_EXCEEDED")

        recipient = event.get("recipient_name")
        expected = event.get("expected_recipient_name")
        if recipient and expected and str(recipient).strip().lower() != str(expected).strip().lower():
            risk_signals.append("RECIPIENT_MISMATCH")

        evidence_values = event.get("evidence_document_types", [])
        evidence_types = {DocumentType(value) if isinstance(value, str) else value for value in evidence_values}
        if purpose_config:
            missing_evidence = set(purpose_config.required_evidence) - evidence_types
            if missing_evidence:
                risk_signals.append("MISSING_REQUIRED_EVIDENCE")
            actions.extend(purpose_config.recovery_actions)

        if risk_signals and "officer_review" not in actions:
            actions.append("officer_review")
        constrained_actions = [action for action in dict.fromkeys(actions) if action in playbook.allowed_action_set]
        return TransactionExceptionResult(
            transaction_id=transaction_id,
            risk_signals=risk_signals,
            recommended_actions=constrained_actions,
            requires_officer_review=bool(risk_signals),
        )

    def _missing_document_action(self, playbook: PlaybookConfig, document_type: DocumentType) -> str:
        action = f"request_{document_type.value}"
        if action in playbook.allowed_action_set:
            return action
        if document_type == DocumentType.RESIDENCE_PROOF and "request_residence_proof" in playbook.allowed_action_set:
            return "request_residence_proof"
        return "officer_review"

    def _first_document(
        self,
        documents: list[ParsedDocument],
        document_type: DocumentType,
    ) -> ParsedDocument | None:
        return next((doc for doc in documents if doc.document_type == document_type), None)

    def _collect_name_values(self, documents: list[ParsedDocument]) -> list[tuple[str, str]]:
        fields = ("full_name", "student_name", "employee_name", "resident_name")
        values: list[tuple[str, str]] = []
        for document in documents:
            for field_name in fields:
                value = document.field_value(field_name)
                if value:
                    values.append((document.document_id, value))
                    break
        return values

    def _canonical_name(self, value: str) -> str:
        return " ".join(value.upper().replace(",", " ").split())

    def _name_token_set(self, value: str) -> tuple[str, ...]:
        return tuple(sorted(self._canonical_name(value).split()))

    def _has_name_order_difference(self, values: list[tuple[str, str]]) -> bool:
        if len(values) < 2:
            return False
        token_sets = {self._name_token_set(value) for _, value in values}
        canonical_values = {self._canonical_name(value) for _, value in values}
        return len(token_sets) == 1 and len(canonical_values) > 1

    def _field_refs(self, document: ParsedDocument, field_name: str) -> list[str]:
        return [field.evidence_ref for field in document.fields if field.field_name == field_name]

