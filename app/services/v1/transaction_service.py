from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal

from sqlmodel import Session

from app.core.exceptions import BadRequestError, NotFoundError
from app.models import Transaction, TransactionType
from app.repositories.account_repository import AccountRepository
from app.repositories.category_repository import CategoryRepository
from app.repositories.transaction_repository import TransactionRepository


class TransactionService:
    def __init__(self, session: Session):
        self.session = session
        self.transaction_repo = TransactionRepository(session)
        self.category_repo = CategoryRepository(session)
        self.account_repo = AccountRepository(session)

    def list_by_user(
        self, user_id: int, transaction_type: TransactionType | None = None
    ) -> Sequence[tuple[Transaction, str | None, str | None]]:
        return self.transaction_repo.get_all_by_user_with_category_and_account(
            user_id, transaction_type
        )

    def get_detail_by_id_and_user(
        self, transaction_id: int, user_id: int
    ) -> tuple[Transaction, str | None, str | None]:
        result = self.transaction_repo.get_by_id_and_user_with_category_and_account(
            transaction_id, user_id
        )
        if result is None:
            raise NotFoundError("Transaction not found")

        return result

    def create(
        self,
        transaction_type: TransactionType,
        amount: Decimal,
        category_id: int,
        account_id: int,
        description: str | None,
        user_id: int,
        date_time: datetime | None = None,
    ) -> tuple[Transaction, str, str]:
        category = self.category_repo.get_by_id_and_user(category_id, user_id)
        if category is None:
            raise NotFoundError("Category not found")

        account = self.account_repo.get_by_id_and_user(account_id, user_id)
        if account is None:
            raise NotFoundError("Account not found")

        if category.type != transaction_type:
            raise BadRequestError(
                f"Invalid category, use an {transaction_type.value} category"
            )

        new_transaction = Transaction(
            type=transaction_type,
            amount=amount,
            category_id=category_id,
            account_id=account_id,
            description=description,
            user_id=user_id,
        )
        if date_time is not None:
            new_transaction.date_time = date_time

        category_name, account_name = category.name, account.name
        self.transaction_repo.add(new_transaction)
        self.session.commit()

        return new_transaction, category_name, account_name

    def update(
        self,
        transaction_id: int,
        user_id: int,
        amount: Decimal | None = None,
        category_id: int | None = None,
        account_id: int | None = None,
        description: str | None = None,
        date_time: datetime | None = None,
    ) -> tuple[Transaction, str | None, str | None]:
        result = self.transaction_repo.get_by_id_and_user_with_category_and_account(
            transaction_id, user_id
        )
        if result is None:
            raise NotFoundError("Transaction not found")

        transaction, category_name, account_name = result

        if category_id is not None:
            category = self.category_repo.get_by_id_and_user(category_id, user_id)
            if category is None:
                raise NotFoundError("Category not found")
            transaction.category_id = category_id
            transaction.type = category.type
            category_name = category.name

        if account_id is not None:
            account = self.account_repo.get_by_id_and_user(account_id, user_id)
            if account is None:
                raise NotFoundError("Account not found")
            transaction.account_id = account_id
            account_name = account.name

        if amount is not None:
            transaction.amount = amount
        if description is not None:
            transaction.description = description
        if date_time is not None:
            transaction.date_time = date_time

        self.session.commit()

        return transaction, category_name, account_name

    def delete(self, transaction_id: int, user_id: int) -> None:
        transaction = self.transaction_repo.get_by_id_and_user(transaction_id, user_id)
        if transaction is None:
            raise NotFoundError("Transaction not found")

        self.transaction_repo.delete(transaction)
        self.session.commit()
