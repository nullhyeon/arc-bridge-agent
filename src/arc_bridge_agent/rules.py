from __future__ import annotations

from collections.abc import Mapping

from arc_bridge_agent.schemas import (
    DocumentType,
    ParsedDocument,
    PlaybookConfig,
    RouteKey,
    TransactionExceptionFinding,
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
                    default_route=RouteKey.SUPPLEMENT_REQUIRED,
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
                    default_route=RouteKey.MANUAL_REVIEW_REQUIRED,
                    affected_documents=[visa_doc.document_id],
                    affected_fields=["visa.visa_type"],
                    evidence_refs=self._field_refs(visa_doc, "visa_type"),
                    recommended_action="officer_review",
                    requires_officer_review=True,
                    requires_manual_review=True,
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
                    default_route=RouteKey.OFFICER_REVIEW_REQUIRED,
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
                    default_route=RouteKey.OFFICER_REVIEW_REQUIRED,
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
        purpose = str(event.get("purpose_id") or event.get("purpose"))
        transaction_id = str(event.get("transaction_id") or event.get("event_id"))
        purpose_config = playbook.transaction_purposes.get(purpose)
        findings: list[TransactionExceptionFinding] = []
        actions: list[str] = []
        reason_codes = {str(code) for code in event.get("sandbox_reason_codes", [])}

        if purpose not in playbook.transaction_purposes:
            findings.append(
                self._transaction_finding(
                    finding_type="PURPOSE_NOT_ALLOWED",
                    severity="high",
                    rule_id="purpose_allowed",
                    default_route=RouteKey.MANUAL_REVIEW_REQUIRED,
                    message=f"Transaction purpose is not allowed for {playbook.playbook_id}: {purpose}",
                    recommended_action="officer_review",
                    requires_officer_review=True,
                    requires_manual_review=True,
                )
            )

        amount = int(event.get("amount", 0) or 0)
        limit = int(event.get("limit", 0) or 0)
        if (limit and amount > limit) or "LIMIT_EXCEEDED" in reason_codes:
            findings.append(
                self._transaction_finding(
                    finding_type="LIMIT_EXCEEDED",
                    severity="high",
                    rule_id="amount_within_limit",
                    default_route=RouteKey.OFFICER_REVIEW_REQUIRED,
                    message="Transaction amount exceeds the limited-account threshold.",
                    recommended_action="officer_review",
                    requires_officer_review=True,
                )
            )

        payee = event.get("payee_name") or event.get("recipient_name")
        expected_payee = event.get("expected_payee_name") or event.get("expected_recipient_name")
        if (
            "PAYEE_MISMATCH" in reason_codes
            or (payee and expected_payee and self._normalized(payee) != self._normalized(expected_payee))
        ):
            findings.append(
                self._transaction_finding(
                    finding_type="PAYEE_MISMATCH",
                    severity="high",
                    rule_id="payee_match",
                    default_route=RouteKey.OFFICER_REVIEW_REQUIRED,
                    message="Transaction payee does not match the linked evidence.",
                    recommended_action="verify_recipient",
                    requires_officer_review=True,
                )
            )

        payer = event.get("payer_name")
        expected_payer = event.get("expected_payer_name")
        if (
            "SALARY_PAYER_MISMATCH" in reason_codes
            or (payer and expected_payer and self._normalized(payer) != self._normalized(expected_payer))
        ):
            findings.append(
                self._transaction_finding(
                    finding_type="SALARY_PAYER_MISMATCH",
                    severity="high",
                    rule_id="salary_payer_match",
                    default_route=RouteKey.OFFICER_REVIEW_REQUIRED,
                    message="Salary payer does not match the employment evidence.",
                    recommended_action="request_salary_payer_confirmation",
                    requires_officer_review=True,
                )
            )

        evidence_values = event.get("evidence_document_types", [])
        evidence_types = {DocumentType(value) if isinstance(value, str) else value for value in evidence_values}
        if purpose_config:
            missing_evidence = set(purpose_config.required_evidence) - evidence_types
            if missing_evidence or "MISSING_EVIDENCE" in reason_codes:
                findings.append(
                    self._transaction_finding(
                        finding_type="MISSING_REQUIRED_EVIDENCE",
                        severity="high",
                        rule_id="required_evidence_present",
                        default_route=RouteKey.USER_SUPPLEMENT_REQUIRED,
                        message="Required evidence for the transaction purpose is missing.",
                        recommended_action=self._first_allowed_action(
                            purpose_config.recovery_actions,
                            fallback="officer_review",
                        ),
                    )
                )
            actions.extend(purpose_config.recovery_actions)

        if "PURPOSE_REQUIRED" in reason_codes or "MISSING_REMITTANCE_PURPOSE" in reason_codes:
            findings.append(
                self._transaction_finding(
                    finding_type="MISSING_REMITTANCE_PURPOSE",
                    severity="medium",
                    rule_id="remittance_purpose_present",
                    default_route=RouteKey.USER_SUPPLEMENT_REQUIRED,
                    message="Overseas remittance purpose explanation is missing.",
                    recommended_action="request_remittance_purpose",
                )
            )

        if "HIGH_RISK_PATTERN" in reason_codes or "REPEATED_HIGH_AMOUNT" in reason_codes:
            findings.append(
                self._transaction_finding(
                    finding_type="HIGH_RISK_PATTERN",
                    severity="high",
                    rule_id="repeated_high_amount",
                    default_route=RouteKey.MANUAL_REVIEW_REQUIRED,
                    message="Repeated high amount pattern requires manual review.",
                    recommended_action="officer_review",
                    requires_officer_review=True,
                    requires_manual_review=True,
                )
            )

        risk_signals = [finding.finding_type for finding in findings]
        if risk_signals and "officer_review" not in actions:
            actions.append("officer_review")
        constrained_actions = [action for action in dict.fromkeys(actions) if action in playbook.allowed_action_set]
        default_route = self._route_for_transaction_findings(findings)
        return TransactionExceptionResult(
            transaction_id=transaction_id,
            event_id=str(event.get("event_id")) if event.get("event_id") else None,
            purpose_id=purpose,
            default_route=default_route,
            risk_signals=risk_signals,
            recommended_actions=constrained_actions,
            findings=findings,
            requires_officer_review=any(finding.requires_officer_review for finding in findings),
            requires_manual_review=any(finding.requires_manual_review for finding in findings),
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

    def _transaction_finding(
        self,
        *,
        finding_type: str,
        severity: str,
        rule_id: str,
        default_route: RouteKey,
        message: str,
        recommended_action: str,
        requires_officer_review: bool = False,
        requires_manual_review: bool = False,
    ) -> TransactionExceptionFinding:
        return TransactionExceptionFinding(
            finding_type=finding_type,
            severity=severity,
            message=message,
            rule_id=rule_id,
            rule_version=RULE_VERSION,
            default_route=default_route,
            recommended_action=recommended_action,
            requires_officer_review=requires_officer_review,
            requires_manual_review=requires_manual_review,
        )

    def _route_for_transaction_findings(
        self,
        findings: list[TransactionExceptionFinding],
    ) -> RouteKey:
        if not findings:
            return RouteKey.TRANSACTION_NORMAL
        routes = {RouteKey(finding.default_route) for finding in findings}
        if RouteKey.MANUAL_REVIEW_REQUIRED in routes:
            return RouteKey.MANUAL_REVIEW_REQUIRED
        if RouteKey.OFFICER_REVIEW_REQUIRED in routes:
            return RouteKey.OFFICER_REVIEW_REQUIRED
        if RouteKey.USER_SUPPLEMENT_REQUIRED in routes:
            return RouteKey.USER_SUPPLEMENT_REQUIRED
        return RouteKey.TRANSACTION_NORMAL

    def _normalized(self, value: object) -> str:
        return str(value).strip().lower()

    def _first_allowed_action(self, actions: list[str], *, fallback: str) -> str:
        return actions[0] if actions else fallback
