from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.dependencies import TransactionServiceDep, UserAuthenticationDep
from app.models import Transaction, TransactionType
from app.schemas.v1.transaction_schema import (
    TransactionCreateRequest,
    TransactionCreateResponse,
    TransactionDetailResponse,
    TransactionListResponse,
    TransactionUpdateRequest,
)

router = APIRouter(prefix="/transactions", tags=["transactions"])


def _to_detail_response(
    transaction: Transaction, category_name: str | None, account_name: str | None
) -> TransactionDetailResponse:
    return TransactionDetailResponse(
        id=transaction.id,
        type=transaction.type,
        amount=transaction.amount,
        category_id=transaction.category_id,
        category_name=category_name if category_name else "Uncategorized",
        account_id=transaction.account_id,
        account_name=account_name if account_name else "Cash",
        description=transaction.description,
        date_time=transaction.date_time,
    )


@router.get("/", response_model=list[TransactionListResponse])
def get_transactions(
    current_user: UserAuthenticationDep,
    transaction_service: TransactionServiceDep,
    transaction_type: Annotated[TransactionType | None, Query(alias="type")] = None,
) -> list[TransactionListResponse]:
    transactions = transaction_service.list_by_user(current_user.id, transaction_type)

    return [
        TransactionListResponse(
            id=transaction.id,
            type=transaction.type,
            amount=transaction.amount,
            category_name=category_name if category_name else "Uncategorized",
            account_name=account_name if account_name else "Cash",
            date_time=transaction.date_time,
        )
        for transaction, category_name, account_name in transactions
    ]


@router.get("/{transaction_id}", response_model=TransactionDetailResponse)
def get_transaction(
    current_user: UserAuthenticationDep,
    transaction_service: TransactionServiceDep,
    transaction_id: int,
) -> TransactionDetailResponse:
    transaction, category_name, account_name = (
        transaction_service.get_detail_by_id_and_user(
            transaction_id=transaction_id, user_id=current_user.id
        )
    )

    return _to_detail_response(transaction, category_name, account_name)


@router.post(
    "/", response_model=TransactionCreateResponse, status_code=status.HTTP_201_CREATED
)
def create_transaction(
    current_user: UserAuthenticationDep,
    transaction_service: TransactionServiceDep,
    transaction_data: TransactionCreateRequest,
) -> TransactionCreateResponse:
    created_transaction, category_name, account_name = transaction_service.create(
        transaction_type=transaction_data.type,
        amount=transaction_data.amount,
        category_id=transaction_data.category_id,
        account_id=transaction_data.account_id,
        description=transaction_data.description,
        user_id=current_user.id,
        date_time=transaction_data.date_time,
    )

    return TransactionCreateResponse(
        created_item=_to_detail_response(
            created_transaction, category_name, account_name
        )
    )


@router.patch("/{transaction_id}", response_model=TransactionDetailResponse)
def update_transaction(
    current_user: UserAuthenticationDep,
    transaction_service: TransactionServiceDep,
    transaction_id: int,
    transaction_data: TransactionUpdateRequest,
) -> TransactionDetailResponse:
    update_data = transaction_data.model_dump(exclude_none=True)

    updated_transaction, category_name, account_name = transaction_service.update(
        transaction_id=transaction_id,
        user_id=current_user.id,
        **update_data,
    )

    return _to_detail_response(updated_transaction, category_name, account_name)


@router.delete("/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transaction(
    current_user: UserAuthenticationDep,
    transaction_service: TransactionServiceDep,
    transaction_id: int,
) -> None:
    transaction_service.delete(transaction_id=transaction_id, user_id=current_user.id)
