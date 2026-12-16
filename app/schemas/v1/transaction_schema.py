from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.models import TransactionType


class TransactionCreateRequest(BaseModel):
    type: TransactionType
    amount: Decimal = Field(gt=0)
    category_id: int
    account_id: int
    description: str | None = None
    date_time: datetime | None = None


class TransactionUpdateRequest(BaseModel):
    amount: Decimal | None = Field(default=None, gt=0)
    category_id: int | None = None
    account_id: int | None = None
    description: str | None = None
    date_time: datetime | None = None


class TransactionListResponse(BaseModel):
    id: int
    type: TransactionType
    amount: Decimal
    category_name: str
    account_name: str
    date_time: datetime


class TransactionDetailResponse(BaseModel):
    id: int
    type: TransactionType
    amount: Decimal
    category_id: int | None
    category_name: str
    account_id: int
    account_name: str
    description: str | None
    date_time: datetime


class TransactionCreateResponse(BaseModel):
    message: str = "Transaction created successfully"
    created_item: TransactionDetailResponse
