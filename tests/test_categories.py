from tests.constants import DEFAULT_CATEGORIES


async def test_default_categories_seeded_on_register(client, user_a):
    response = await client.get("/api/v1/categories", headers=user_a["headers"])

    assert response.status_code == 200
    categories = response.json()
    assert len(categories) == 5
    assert {category["name"] for category in categories} == DEFAULT_CATEGORIES
    assert all(category["is_default"] for category in categories)


async def test_create_custom_category(client, user_a):
    response = await client.post(
        "/api/v1/categories",
        headers=user_a["headers"],
        json={"name": "  Groceries  "},
    )

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Groceries"
    assert data["is_default"] is False


async def test_duplicate_category_name_returns_conflict(client, user_a):
    response = await client.post(
        "/api/v1/categories",
        headers=user_a["headers"],
        json={"name": "food"},
    )

    assert response.status_code == 409


async def test_rename_category(client, user_a, categories_a):
    response = await client.patch(
        f"/api/v1/categories/{categories_a['Other']}",
        headers=user_a["headers"],
        json={"name": "Miscellaneous"},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Miscellaneous"


async def test_rename_to_existing_name_returns_conflict(client, user_a, categories_a):
    response = await client.patch(
        f"/api/v1/categories/{categories_a['Other']}",
        headers=user_a["headers"],
        json={"name": "Food"},
    )

    assert response.status_code == 409


async def test_rename_to_blank_name_returns_422(client, user_a, categories_a):
    response = await client.patch(
        f"/api/v1/categories/{categories_a['Other']}",
        headers=user_a["headers"],
        json={"name": "   "},
    )

    assert response.status_code == 422


async def test_delete_empty_category(client, user_a, categories_a):
    response = await client.delete(
        f"/api/v1/categories/{categories_a['Shopping']}",
        headers=user_a["headers"],
    )

    assert response.status_code == 204

    remaining = await client.get("/api/v1/categories", headers=user_a["headers"])
    assert "Shopping" not in [category["name"] for category in remaining.json()]


async def test_delete_category_with_expenses_returns_conflict(
    client, user_a, categories_a, make_expense
):
    await make_expense(user_a["headers"], categories_a["Food"])

    response = await client.delete(
        f"/api/v1/categories/{categories_a['Food']}",
        headers=user_a["headers"],
    )

    assert response.status_code == 409
