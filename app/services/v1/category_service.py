from collections.abc import Sequence

from sqlmodel import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models import Category, TransactionType
from app.repositories.category_repository import CategoryRepository
from app.repositories.transaction_repository import TransactionRepository


class CategoryService:
    def __init__(self, session: Session):
        self.session = session
        self.category_repo = CategoryRepository(session)
        self.transaction_repo = TransactionRepository(session)

    def list_by_user(self, user_id: int) -> Sequence[Category]:
        return self.category_repo.get_all_by_user(user_id)

    def get_by_id_and_user(self, category_id: int, user_id: int) -> Category:
        category = self.category_repo.get_by_id_and_user(category_id, user_id)

        if category is None:
            raise NotFoundError("Category not found")

        return category

    def create(self, name: str, type: TransactionType, user_id: int) -> Category:
        if self.category_repo.exists_by_name_and_user(name, user_id):
            raise ConflictError(f"Category '{name}' already exists")

        new_category = Category(name=name, type=type, user_id=user_id)
        self.category_repo.add(new_category)
        self.session.commit()
        self.session.refresh(new_category)

        return new_category

    def update(
        self,
        category_id: int,
        user_id: int,
        name: str | None,
        type: TransactionType | None,
    ) -> Category:
        category = self.category_repo.get_by_id_and_user(category_id, user_id)

        if category is None:
            raise NotFoundError("Category not found")

        if (
            type is not None
            and type != category.type
            and self.transaction_repo.exists_by_category(category_id)
        ):
            raise ConflictError(
                "Cannot change category type as it is already used by existing transactions"
            )

        if name is not None and name != category.name:
            if self.category_repo.exists_by_name_and_user(
                name, user_id, exclude_id=category_id
            ):
                raise ConflictError(f"Category '{name}' already exists")
            category.name = name

        if type is not None:
            category.type = type

        self.session.commit()
        self.session.refresh(category)

        return category

    def delete(self, category_id: int, user_id: int) -> None:
        category = self.category_repo.get_by_id_and_user(category_id, user_id)

        if category is None:
            raise NotFoundError("Category not found")

        if self.transaction_repo.exists_by_category(category_id):
            raise ConflictError("Cannot delete category that is in use")

        self.category_repo.delete(category)
        self.session.commit()
