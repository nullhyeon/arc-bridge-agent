from __future__ import annotations

from fastapi import APIRouter, Depends, status

from arc_bridge_agent.api.dependencies import get_mock_banking_service
from arc_bridge_agent.api.routes._errors import handle_service_call
from arc_bridge_agent.api.schemas import BankingDepositRequest, BankingTransferRequest
from arc_bridge_agent.services.mock_banking_service import MockBankingService


router = APIRouter(prefix="/banking")


@router.post("/cases/{case_id}/limited-account", status_code=status.HTTP_201_CREATED)
def create_limited_account(
    case_id: str,
    service: MockBankingService = Depends(get_mock_banking_service),
):
    return handle_service_call(lambda: service.create_limited_account(case_id=case_id))


@router.get("/accounts/{account_id}")
def get_account(
    account_id: str,
    service: MockBankingService = Depends(get_mock_banking_service),
):
    return handle_service_call(lambda: service.get_account(account_id=account_id))


@router.post("/accounts/{account_id}/deposits", status_code=status.HTTP_201_CREATED)
def create_deposit(
    account_id: str,
    request: BankingDepositRequest,
    service: MockBankingService = Depends(get_mock_banking_service),
):
    return handle_service_call(
        lambda: service.create_deposit(
            account_id=account_id,
            amount=request.amount,
            currency=request.currency,
            purpose_id=request.purpose_id,
            payer_name=request.payer_name,
            expected_payer_name=request.expected_payer_name,
        )
    )


@router.post("/accounts/{account_id}/transfers", status_code=status.HTTP_201_CREATED)
def create_transfer(
    account_id: str,
    request: BankingTransferRequest,
    service: MockBankingService = Depends(get_mock_banking_service),
):
    return handle_service_call(
        lambda: service.create_transfer(
            account_id=account_id,
            amount=request.amount,
            currency=request.currency,
            purpose_id=request.purpose_id,
            payee_name=request.payee_name,
            expected_payee_name=request.expected_payee_name,
            evidence_document_types=request.evidence_document_types,
        )
    )


@router.get("/accounts/{account_id}/transactions")
def list_transactions(
    account_id: str,
    service: MockBankingService = Depends(get_mock_banking_service),
):
    return handle_service_call(lambda: service.list_transactions(account_id=account_id))
