from collections.abc import Sequence
from decimal import Decimal

from sqlmodel import Session, case, col, func, select

from app.models import Account, Category, Transaction, TransactionType


class TransactionRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_by_id_and_user(
        self, transaction_id: int, user_id: int
    ) -> Transaction | None:
        statement = select(Transaction).where(
            Transaction.id == transaction_id,
            Transaction.user_id == user_id,
        )
        return self.session.exec(statement).first()

    def get_all_by_user_with_category_and_account(
        self, user_id: int, transaction_type: TransactionType | None = None
    ) -> Sequence[tuple[Transaction, str | None, str | None]]:
        statement = (
            select(Transaction, Category.name, Account.name)
            .outerjoin(Category, col(Transaction.category_id) == Category.id)
            .outerjoin(Account, col(Transaction.account_id) == Account.id)
            .where(Transaction.user_id == user_id)
        )
        if transaction_type is not None:
            statement = statement.where(Transaction.type == transaction_type)
        return self.session.exec(statement).all()

    def exists_by_category(self, category_id: int) -> bool:
        statement = select(Transaction).where(Transaction.category_id == category_id)
        return self.session.exec(statement).first() is not None

    def exists_by_account(self, account_id: int) -> bool:
        statement = select(Transaction).where(Transaction.account_id == account_id)
        return self.session.exec(statement).first() is not None

    def add(self, transaction: Transaction) -> Transaction:
        self.session.add(transaction)
        self.session.flush()
        return transaction

    def delete(self, transaction: Transaction) -> None:
        self.session.delete(transaction)
        self.session.flush()

    def get_total_balance_by_account(self, account_id: int) -> Decimal:
        statement = select(func.sum(self._signed_amount())).where(
            Transaction.account_id == account_id
        )
        return self.session.exec(statement).first() or Decimal(0)

    def get_total_balance_across_accounts_by_user(self, user_id: int) -> Decimal:
        statement = select(func.sum(self._signed_amount())).where(
            Transaction.user_id == user_id
        )
        return self.session.exec(statement).first() or Decimal(0)

    def get_by_id_and_user_with_category_and_account(
        self, transaction_id: int, user_id: int
    ) -> tuple[Transaction, str | None, str | None] | None:
        statement = (
            select(Transaction, Category.name, Account.name)
            .outerjoin(Category, col(Transaction.category_id) == Category.id)
            .outerjoin(Account, col(Transaction.account_id) == Account.id)
            .where(Transaction.id == transaction_id, Transaction.user_id == user_id)
        )
        return self.session.exec(statement).first()

    def _signed_amount(self):
        return case(
            (Transaction.type == TransactionType.income, Transaction.amount),
            else_=-Transaction.amount,
        )
