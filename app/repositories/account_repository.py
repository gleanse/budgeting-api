from decimal import Decimal

from sqlmodel import Session, case, col, func, select

from app.models import Account, Transaction, TransactionType


class AccountRepository:
    def __init__(self, session: Session):
        self.session = session

    def exists_by_name_and_user(self, name, user_id) -> bool:
        """Check if account name already exists for user"""
        statement = select(Account).where(
            Account.name == name, Account.user_id == user_id
        )
        return self.session.exec(statement).first() is not None

    def get_all_by_user_with_balance(
        self, user_id: int
    ) -> list[tuple[Account, Decimal]]:
        """list of all accounts with their total balance"""
        signed_amount = case(
            (Transaction.type == TransactionType.income, Transaction.amount),
            else_=-Transaction.amount,
        )
        net_subq = (
            select(
                Transaction.account_id,
                func.coalesce(func.sum(signed_amount), 0).label("net_total"),
            )
            .group_by(col(Transaction.account_id))
            .subquery()
        )
        statement = (
            select(
                Account,
                (
                    Account.initial_balance + func.coalesce(net_subq.c.net_total, 0)
                ).label("total_balance"),
            )
            .outerjoin(net_subq, net_subq.c.account_id == Account.id)
            .where(Account.user_id == user_id)
        )
        return self.session.exec(statement).all()

    def get_by_id_and_user(self, account_id: int, user_id: int) -> Account | None:
        statement = select(Account).where(
            Account.id == account_id, Account.user_id == user_id
        )
        return self.session.exec(statement).first()

    def get_total_initial_balance_by_user(self, user_id: int) -> Decimal:
        statement = select(func.sum(Account.initial_balance)).where(
            Account.user_id == user_id
        )
        result = self.session.exec(statement).first()

        return result or Decimal(0)

    def save(self, account: Account) -> Account:
        """insert or update account"""
        self.session.add(account)
        self.session.commit()
        self.session.refresh(account)

        return account

    def delete(self, account: Account) -> None:
        self.session.delete(account)
        self.session.commit()
