from decimal import Decimal

URL = "/api/v1/accounts/"
TRANSACTIONS_URL = "/api/v1/transactions/"


def create_account(client, headers, name="Savings", initial_balance="100.00"):
    return client.post(
        URL,
        json={"name": name, "initial_balance": initial_balance},
        headers=headers,
    )


def add_transaction(client, headers, category, account_id, kind, amount):
    response = client.post(
        TRANSACTIONS_URL,
        json={
            "type": kind,
            "amount": amount,
            "category_id": category["id"],
            "account_id": account_id,
        },
        headers=headers,
    )
    assert response.status_code == 201


class TestDefaultAccount:
    def test_new_user_has_default_cash_account(self, client, headers):
        response = client.get(URL, headers=headers)
        assert response.status_code == 200
        assert len(response.json()) == 1
        assert response.json()[0]["name"] == "Cash"
        assert Decimal(response.json()[0]["total_balance"]) == Decimal(0)


class TestGetAccounts:
    def test_get_accounts_only_own(self, client, headers, other_headers):
        create_account(client, headers)
        mine = client.get(URL, headers=headers).json()
        theirs = client.get(URL, headers=other_headers).json()
        assert sorted(item["name"] for item in mine) == ["Cash", "Savings"]
        assert [item["name"] for item in theirs] == ["Cash"]

    def test_get_accounts_includes_balance(self, client, headers):
        create_account(client, headers, initial_balance="100.00")
        items = client.get(URL, headers=headers).json()
        savings = next(item for item in items if item["name"] == "Savings")
        assert Decimal(savings["total_balance"]) == Decimal(100)

    def test_get_accounts_unauthorized(self, client):
        response = client.get(URL)
        assert response.status_code == 401


class TestGetAccount:
    def test_get_account_success(self, client, headers):
        created = create_account(client, headers).json()["created_item"]
        response = client.get(f"{URL}{created['id']}", headers=headers)
        assert response.status_code == 200
        assert response.json()["id"] == created["id"]
        assert response.json()["name"] == "Savings"
        assert Decimal(response.json()["initial_balance"]) == Decimal(100)
        assert Decimal(response.json()["total_balance"]) == Decimal(100)

    def test_get_account_not_found(self, client, headers):
        response = client.get(f"{URL}999999", headers=headers)
        assert response.status_code == 404

    def test_get_account_of_other_user(self, client, headers, other_headers):
        created = create_account(client, headers).json()["created_item"]
        response = client.get(f"{URL}{created['id']}", headers=other_headers)
        assert response.status_code == 404

    def test_get_account_unauthorized(self, client):
        response = client.get(f"{URL}1")
        assert response.status_code == 401


class TestCreateAccount:
    def test_create_account_success(self, client, headers):
        response = create_account(client, headers, "Savings", "250.00")
        # current behavior is 200, categories and transactions return 201
        assert response.status_code == 200
        item = response.json()["created_item"]
        assert item["name"] == "Savings"
        assert Decimal(item["initial_balance"]) == Decimal(250)
        assert Decimal(item["total_balance"]) == Decimal(250)
        assert response.json()["message"] == "Account created successfully"

    def test_create_account_duplicate_name(self, client, headers):
        create_account(client, headers)
        response = create_account(client, headers)
        assert response.status_code == 409
        assert "already exists" in response.json()["detail"]

    def test_create_account_same_name_other_user(self, client, headers, other_headers):
        create_account(client, headers)
        response = create_account(client, other_headers)
        assert response.status_code == 200

    def test_create_account_empty_name(self, client, headers):
        response = create_account(client, headers, name="")
        assert response.status_code == 422

    def test_create_account_name_too_long(self, client, headers):
        response = create_account(client, headers, name="a" * 51)
        assert response.status_code == 422

    def test_create_account_negative_balance(self, client, headers):
        response = create_account(client, headers, initial_balance="-1")
        assert response.status_code == 422

    def test_create_account_missing_balance(self, client, headers):
        response = client.post(URL, json={"name": "Savings"}, headers=headers)
        assert response.status_code == 422

    def test_create_account_unauthorized(self, client):
        response = client.post(URL, json={"name": "Savings", "initial_balance": "0"})
        assert response.status_code == 401


class TestUpdateAccount:
    def test_update_account_name(self, client, headers):
        created = create_account(client, headers).json()["created_item"]
        response = client.patch(
            f"{URL}{created['id']}", json={"name": "Emergency"}, headers=headers
        )
        assert response.status_code == 200
        assert response.json()["name"] == "Emergency"

    def test_update_account_same_name(self, client, headers):
        created = create_account(client, headers).json()["created_item"]
        response = client.patch(
            f"{URL}{created['id']}", json={"name": "Savings"}, headers=headers
        )
        assert response.status_code == 200

    def test_update_account_duplicate_name(self, client, headers):
        created = create_account(client, headers).json()["created_item"]
        response = client.patch(
            f"{URL}{created['id']}", json={"name": "Cash"}, headers=headers
        )
        assert response.status_code == 409
        assert "already exists" in response.json()["detail"]

    def test_update_account_empty_body_keeps_name(self, client, headers):
        created = create_account(client, headers).json()["created_item"]
        response = client.patch(f"{URL}{created['id']}", json={}, headers=headers)
        assert response.status_code == 200
        assert response.json()["name"] == "Savings"

    def test_update_account_not_found(self, client, headers):
        response = client.patch(f"{URL}999999", json={"name": "X"}, headers=headers)
        assert response.status_code == 404

    def test_update_account_of_other_user(self, client, headers, other_headers):
        created = create_account(client, headers).json()["created_item"]
        response = client.patch(
            f"{URL}{created['id']}", json={"name": "Hacked"}, headers=other_headers
        )
        assert response.status_code == 404

    def test_update_account_returns_current_balance(
        self, client, headers, created_category
    ):
        created = create_account(client, headers).json()["created_item"]
        add_transaction(
            client, headers, created_category, created["id"], "income", "50"
        )
        response = client.patch(
            f"{URL}{created['id']}", json={"name": "Emergency"}, headers=headers
        )
        assert Decimal(response.json()["total_balance"]) == Decimal(150)


class TestDeleteAccount:
    def test_delete_account_success(self, client, headers):
        created = create_account(client, headers).json()["created_item"]
        response = client.delete(f"{URL}{created['id']}", headers=headers)
        assert response.status_code == 204
        assert client.get(f"{URL}{created['id']}", headers=headers).status_code == 404

    def test_delete_account_not_found(self, client, headers):
        response = client.delete(f"{URL}999999", headers=headers)
        assert response.status_code == 404

    def test_delete_account_of_other_user(self, client, headers, other_headers):
        created = create_account(client, headers).json()["created_item"]
        response = client.delete(f"{URL}{created['id']}", headers=other_headers)
        assert response.status_code == 404
        assert client.get(f"{URL}{created['id']}", headers=headers).status_code == 200

    def test_delete_account_in_use(self, client, headers, created_category):
        created = create_account(client, headers).json()["created_item"]
        add_transaction(
            client, headers, created_category, created["id"], "income", "10"
        )
        response = client.delete(f"{URL}{created['id']}", headers=headers)
        assert response.status_code == 409
        assert "in use" in response.json()["detail"]

    def test_delete_account_unauthorized(self, client):
        response = client.delete(f"{URL}1")
        assert response.status_code == 401


class TestOverallBalance:
    def test_overall_balance_sums_all_accounts(
        self, client, headers, created_category, created_expense_category, account
    ):
        savings = create_account(client, headers, initial_balance="100.00").json()
        savings_id = savings["created_item"]["id"]
        add_transaction(client, headers, created_category, savings_id, "income", "50")
        add_transaction(
            client, headers, created_expense_category, account["id"], "expense", "20"
        )
        response = client.get(f"{URL}balance/overall", headers=headers)
        assert response.status_code == 200
        assert Decimal(response.json()["total_balance"]) == Decimal(130)

    def test_overall_balance_unauthorized(self, client):
        response = client.get(f"{URL}balance/overall")
        assert response.status_code == 401
