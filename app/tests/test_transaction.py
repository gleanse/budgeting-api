from decimal import Decimal

import pytest

URL = "/api/v1/transactions/"


def transaction_payload(category, account, **overrides):
    payload = {
        "type": "income",
        "amount": "100.00",
        "category_id": category["id"],
        "account_id": account["id"],
        "description": "test transaction",
    }
    payload.update(overrides)
    return payload


def create_transaction(client, headers, category, account, **overrides):
    response = client.post(
        URL,
        json=transaction_payload(category, account, **overrides),
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()["created_item"]


def get_balance(client, headers, account):
    response = client.get(f"/api/v1/accounts/{account['id']}", headers=headers)
    return Decimal(response.json()["total_balance"])


class TestCreateTransaction:
    def test_create_income_success(self, client, headers, created_category, account):
        response = client.post(
            URL,
            json=transaction_payload(created_category, account),
            headers=headers,
        )
        assert response.status_code == 201
        item = response.json()["created_item"]
        assert item["type"] == "income"
        assert Decimal(item["amount"]) == Decimal("100.00")
        assert item["category_name"] == created_category["name"]
        assert item["account_name"] == account["name"]
        assert item["description"] == "test transaction"

    def test_create_expense_success(
        self, client, headers, created_expense_category, account
    ):
        response = client.post(
            URL,
            json=transaction_payload(created_expense_category, account, type="expense"),
            headers=headers,
        )
        assert response.status_code == 201
        assert response.json()["created_item"]["type"] == "expense"

    def test_create_category_type_mismatch(
        self, client, headers, created_category, account
    ):
        response = client.post(
            URL,
            json=transaction_payload(created_category, account, type="expense"),
            headers=headers,
        )
        assert response.status_code == 400
        assert "Invalid category" in response.json()["detail"]

    def test_create_category_not_found(
        self, client, headers, created_category, account
    ):
        response = client.post(
            URL,
            json=transaction_payload({"id": 999999}, account),
            headers=headers,
        )
        assert response.status_code == 404

    def test_create_account_not_found(self, client, headers, created_category):
        response = client.post(
            URL,
            json=transaction_payload(created_category, {"id": 999999}),
            headers=headers,
        )
        assert response.status_code == 404

    @pytest.mark.parametrize("amount", ["0", "-5"])
    def test_create_invalid_amount(
        self, client, headers, created_category, account, amount
    ):
        response = client.post(
            URL,
            json=transaction_payload(created_category, account, amount=amount),
            headers=headers,
        )
        assert response.status_code == 422

    def test_create_invalid_type(self, client, headers, created_category, account):
        response = client.post(
            URL,
            json=transaction_payload(created_category, account, type="transfer"),
            headers=headers,
        )
        assert response.status_code == 422

    def test_create_with_other_users_category(
        self, client, headers, other_headers, account
    ):
        other_category = client.post(
            "/api/v1/categories/",
            json={"name": "Theirs", "type": "income"},
            headers=other_headers,
        ).json()["created_item"]
        response = client.post(
            URL,
            json=transaction_payload(other_category, account),
            headers=headers,
        )
        assert response.status_code == 404

    def test_create_unauthorized(self, client, created_category, account):
        response = client.post(URL, json=transaction_payload(created_category, account))
        assert response.status_code == 401


class TestGetTransactions:
    def test_get_transactions_empty(self, client, headers):
        response = client.get(URL, headers=headers)
        assert response.status_code == 200
        assert response.json() == []

    def test_get_transactions_with_data(
        self, client, headers, created_category, account
    ):
        created = create_transaction(client, headers, created_category, account)
        response = client.get(URL, headers=headers)
        assert response.status_code == 200
        assert len(response.json()) == 1
        assert response.json()[0]["id"] == created["id"]
        assert response.json()[0]["category_name"] == created_category["name"]

    def test_get_transactions_filter_by_type(
        self, client, headers, created_category, created_expense_category, account
    ):
        create_transaction(client, headers, created_category, account)
        create_transaction(
            client, headers, created_expense_category, account, type="expense"
        )

        all_items = client.get(URL, headers=headers).json()
        incomes = client.get(URL, params={"type": "income"}, headers=headers).json()
        expenses = client.get(URL, params={"type": "expense"}, headers=headers).json()

        assert len(all_items) == 2
        assert [item["type"] for item in incomes] == ["income"]
        assert [item["type"] for item in expenses] == ["expense"]

    def test_get_transactions_invalid_type_filter(self, client, headers):
        response = client.get(URL, params={"type": "transfer"}, headers=headers)
        assert response.status_code == 422

    def test_get_transactions_only_own(
        self, client, headers, other_headers, created_category, account
    ):
        create_transaction(client, headers, created_category, account)
        response = client.get(URL, headers=other_headers)
        assert response.json() == []

    def test_get_transactions_unauthorized(self, client):
        response = client.get(URL)
        assert response.status_code == 401


class TestGetTransaction:
    def test_get_transaction_success(self, client, headers, created_category, account):
        created = create_transaction(client, headers, created_category, account)
        response = client.get(f"{URL}{created['id']}", headers=headers)
        assert response.status_code == 200
        assert response.json()["id"] == created["id"]
        assert response.json()["account_id"] == account["id"]

    def test_get_transaction_not_found(self, client, headers):
        response = client.get(f"{URL}999999", headers=headers)
        assert response.status_code == 404

    def test_get_transaction_of_other_user(
        self, client, headers, other_headers, created_category, account
    ):
        created = create_transaction(client, headers, created_category, account)
        response = client.get(f"{URL}{created['id']}", headers=other_headers)
        assert response.status_code == 404


class TestUpdateTransaction:
    def test_update_amount_and_description(
        self, client, headers, created_category, account
    ):
        created = create_transaction(client, headers, created_category, account)
        response = client.patch(
            f"{URL}{created['id']}",
            json={"amount": "250.50", "description": "updated"},
            headers=headers,
        )
        assert response.status_code == 200
        assert Decimal(response.json()["amount"]) == Decimal("250.50")
        assert response.json()["description"] == "updated"

    def test_update_category_changes_type_on_same_row(
        self, client, headers, created_category, created_expense_category, account
    ):
        created = create_transaction(client, headers, created_category, account)
        response = client.patch(
            f"{URL}{created['id']}",
            json={"category_id": created_expense_category["id"]},
            headers=headers,
        )
        assert response.status_code == 200
        assert response.json()["id"] == created["id"]
        assert response.json()["type"] == "expense"
        assert response.json()["category_name"] == created_expense_category["name"]
        assert len(client.get(URL, headers=headers).json()) == 1

    def test_update_not_found(self, client, headers):
        response = client.patch(f"{URL}999999", json={"amount": "5"}, headers=headers)
        assert response.status_code == 404

    def test_update_category_not_found(
        self, client, headers, created_category, account
    ):
        created = create_transaction(client, headers, created_category, account)
        response = client.patch(
            f"{URL}{created['id']}", json={"category_id": 999999}, headers=headers
        )
        assert response.status_code == 404

    def test_update_to_other_users_account(
        self, client, headers, other_headers, created_category, account
    ):
        created = create_transaction(client, headers, created_category, account)
        other_account = client.get("/api/v1/accounts/", headers=other_headers).json()[0]
        response = client.patch(
            f"{URL}{created['id']}",
            json={"account_id": other_account["id"]},
            headers=headers,
        )
        assert response.status_code == 404

    def test_update_invalid_amount(self, client, headers, created_category, account):
        created = create_transaction(client, headers, created_category, account)
        response = client.patch(
            f"{URL}{created['id']}", json={"amount": "-1"}, headers=headers
        )
        assert response.status_code == 422


class TestDeleteTransaction:
    def test_delete_success(self, client, headers, created_category, account):
        created = create_transaction(client, headers, created_category, account)
        response = client.delete(f"{URL}{created['id']}", headers=headers)
        assert response.status_code == 204
        assert client.get(f"{URL}{created['id']}", headers=headers).status_code == 404

    def test_delete_not_found(self, client, headers):
        response = client.delete(f"{URL}999999", headers=headers)
        assert response.status_code == 404

    def test_delete_of_other_user(
        self, client, headers, other_headers, created_category, account
    ):
        created = create_transaction(client, headers, created_category, account)
        response = client.delete(f"{URL}{created['id']}", headers=other_headers)
        assert response.status_code == 404
        assert client.get(f"{URL}{created['id']}", headers=headers).status_code == 200


class TestTransactionEffects:
    def test_balance_reflects_income_and_expense(
        self, client, headers, created_category, created_expense_category, account
    ):
        assert get_balance(client, headers, account) == Decimal(0)
        create_transaction(client, headers, created_category, account, amount="100")
        create_transaction(
            client,
            headers,
            created_expense_category,
            account,
            type="expense",
            amount="30",
        )
        assert get_balance(client, headers, account) == Decimal(70)

        overall = client.get("/api/v1/accounts/balance/overall", headers=headers)
        assert Decimal(overall.json()["total_balance"]) == Decimal(70)

    def test_changing_category_flips_balance(
        self, client, headers, created_category, created_expense_category, account
    ):
        created = create_transaction(
            client, headers, created_category, account, amount="100"
        )
        assert get_balance(client, headers, account) == Decimal(100)

        client.patch(
            f"{URL}{created['id']}",
            json={"category_id": created_expense_category["id"]},
            headers=headers,
        )
        assert get_balance(client, headers, account) == Decimal(-100)

    def test_delete_restores_balance(self, client, headers, created_category, account):
        created = create_transaction(
            client, headers, created_category, account, amount="100"
        )
        client.delete(f"{URL}{created['id']}", headers=headers)
        assert get_balance(client, headers, account) == Decimal(0)

    def test_cannot_delete_account_with_transactions(
        self, client, headers, created_category, account
    ):
        create_transaction(client, headers, created_category, account)
        response = client.delete(f"/api/v1/accounts/{account['id']}", headers=headers)
        assert response.status_code == 409

    def test_cannot_delete_category_with_transactions(
        self, client, headers, created_category, account
    ):
        create_transaction(client, headers, created_category, account)
        response = client.delete(
            f"/api/v1/categories/{created_category['id']}", headers=headers
        )
        assert response.status_code == 409

    def test_cannot_change_category_type_with_transactions(
        self, client, headers, created_category, account
    ):
        create_transaction(client, headers, created_category, account)
        response = client.patch(
            f"/api/v1/categories/{created_category['id']}",
            json={"type": "expense"},
            headers=headers,
        )
        assert response.status_code == 409
