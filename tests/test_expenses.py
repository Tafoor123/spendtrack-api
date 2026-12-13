import uuid

import pytest


async def test_create_expense(client, user_a, categories_a):
    response = await client.post(
        "/api/v1/expenses",
        headers=user_a["headers"],
        json={
            "amount": "42.75",
            "category_id": categories_a["Food"],
            "expense_date": "2025-03-10",
            "description": "Groceries",
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["amount"] == pytest.approx(42.75)
    assert data["description"] == "Groceries"
    assert data["category_id"] == categories_a["Food"]


async def test_create_expense_invalid_amounts_return_422(client, user_a, categories_a):
    for amount in ("0", "-15.00"):
        response = await client.post(
            "/api/v1/expenses",
            headers=user_a["headers"],
            json={"amount": amount, "category_id": categories_a["Food"]},
        )
        assert response.status_code == 422


async def test_create_expense_unknown_category_returns_404(client, user_a):
    response = await client.post(
        "/api/v1/expenses",
        headers=user_a["headers"],
        json={"amount": "10.00", "category_id": str(uuid.uuid4())},
    )

    assert response.status_code == 404


async def test_filter_expenses_by_category(client, user_a, categories_a, make_expense):
    await make_expense(user_a["headers"], categories_a["Food"], amount="10.00")
    await make_expense(user_a["headers"], categories_a["Transport"], amount="20.00")

    response = await client.get(
        "/api/v1/expenses",
        headers=user_a["headers"],
        params={"category_id": categories_a["Food"]},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["category_id"] == categories_a["Food"]


async def test_filter_expenses_by_date_range(
    client, user_a, categories_a, make_expense
):
    await make_expense(
        user_a["headers"], categories_a["Food"], expense_date="2025-01-10"
    )
    await make_expense(
        user_a["headers"], categories_a["Food"], expense_date="2025-02-15"
    )
    await make_expense(
        user_a["headers"], categories_a["Food"], expense_date="2025-03-20"
    )

    response = await client.get(
        "/api/v1/expenses",
        headers=user_a["headers"],
        params={"date_from": "2025-02-01", "date_to": "2025-02-28"},
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1


async def test_filter_expenses_by_search_text(
    client, user_a, categories_a, make_expense
):
    await make_expense(
        user_a["headers"], categories_a["Food"], description="Pizza night"
    )
    await make_expense(
        user_a["headers"], categories_a["Food"], description="Fuel refill"
    )

    response = await client.get(
        "/api/v1/expenses", headers=user_a["headers"], params={"q": "pizza"}
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1


async def test_filter_expenses_by_amount_range(
    client, user_a, categories_a, make_expense
):
    for amount in ("5.00", "50.00", "500.00"):
        await make_expense(user_a["headers"], categories_a["Food"], amount=amount)

    response = await client.get(
        "/api/v1/expenses",
        headers=user_a["headers"],
        params={"min_amount": "10", "max_amount": "100"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["amount"] == pytest.approx(50.00)


async def test_expense_pagination(client, user_a, categories_a, make_expense):
    for index in range(5):
        await make_expense(
            user_a["headers"],
            categories_a["Food"],
            amount=f"{10 + index}.00",
            expense_date=f"2025-03-{10 + index:02d}",
        )

    first_page = await client.get(
        "/api/v1/expenses",
        headers=user_a["headers"],
        params={"page": 1, "page_size": 2},
    )

    assert first_page.status_code == 200
    data = first_page.json()
    assert data["total"] == 5
    assert data["pages"] == 3
    assert len(data["items"]) == 2

    last_page = await client.get(
        "/api/v1/expenses",
        headers=user_a["headers"],
        params={"page": 3, "page_size": 2},
    )
    assert len(last_page.json()["items"]) == 1


async def test_sort_expenses_by_amount(client, user_a, categories_a, make_expense):
    for amount in ("30.00", "10.00", "20.00"):
        await make_expense(user_a["headers"], categories_a["Food"], amount=amount)

    response = await client.get(
        "/api/v1/expenses",
        headers=user_a["headers"],
        params={"sort_by": "amount", "order": "asc"},
    )

    amounts = [item["amount"] for item in response.json()["items"]]
    assert amounts == sorted(amounts)


async def test_invalid_date_range_returns_422(client, user_a):
    response = await client.get(
        "/api/v1/expenses",
        headers=user_a["headers"],
        params={"date_from": "2025-05-01", "date_to": "2025-04-01"},
    )

    assert response.status_code == 422


async def test_invalid_amount_range_returns_422(client, user_a):
    response = await client.get(
        "/api/v1/expenses",
        headers=user_a["headers"],
        params={"min_amount": "100", "max_amount": "10"},
    )

    assert response.status_code == 422


async def test_get_update_delete_expense(client, user_a, categories_a, make_expense):
    expense = await make_expense(user_a["headers"], categories_a["Food"])

    get_response = await client.get(
        f"/api/v1/expenses/{expense['id']}", headers=user_a["headers"]
    )
    assert get_response.status_code == 200

    update_response = await client.patch(
        f"/api/v1/expenses/{expense['id']}",
        headers=user_a["headers"],
        json={"amount": "99.99", "description": "Updated description"},
    )
    assert update_response.status_code == 200
    assert update_response.json()["amount"] == pytest.approx(99.99)
    assert update_response.json()["description"] == "Updated description"

    delete_response = await client.delete(
        f"/api/v1/expenses/{expense['id']}", headers=user_a["headers"]
    )
    assert delete_response.status_code == 204

    missing_response = await client.get(
        f"/api/v1/expenses/{expense['id']}", headers=user_a["headers"]
    )
    assert missing_response.status_code == 404


async def test_get_unknown_expense_returns_404(client, user_a):
    response = await client.get(
        f"/api/v1/expenses/{uuid.uuid4()}", headers=user_a["headers"]
    )

    assert response.status_code == 404
