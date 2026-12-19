from pydantic import BaseModel

from app.models import TransactionType


class CategoryCreateRequest(BaseModel):
    name: str
    type: TransactionType


class CategoryUpdateRequest(BaseModel):
    name: str | None = None
    type: TransactionType | None = None


class CategoryResponse(BaseModel):
    id: int
    user_id: int
    name: str
    type: TransactionType


class CategoryCreateResponse(BaseModel):
    message: str = "Category created successfully"
    created_item: CategoryResponse
