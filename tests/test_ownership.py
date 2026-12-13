import uuid

import pytest


async def test_users_cannot_access_each_others_expenses(
    client, user_a, user_b, categories_a, make_expense
):
    expense = await make_expense(user_a["headers"], categories_a["Food"])

    get_response = await client.get(
        f"/api/v1/expenses/{expense['id']}", headers=user_b["headers"]
    )
    assert get_response.status_code == 404

    patch_response = await client.patch(
        f"/api/v1/expenses/{expense['id']}",
        headers=user_b["headers"],
        json={"amount": "1.00"},
    )
    assert patch_response.status_code == 404

    delete_response = await client.delete(
        f"/api/v1/expenses/{expense['id']}", headers=user_b["headers"]
    )
    assert delete_response.status_code == 404

    still_there = await client.get(
        f"/api/v1/expenses/{expense['id']}", headers=user_a["headers"]
    )
    assert still_there.status_code == 200


async def test_users_cannot_use_foreign_categories(
    client, user_a, user_b, categories_a
):
    response = await client.post(
        "/api/v1/expenses",
        headers=user_b["headers"],
        json={"amount": "15.00", "category_id": categories_a["Food"]},
    )

    assert response.status_code == 404


async def test_users_cannot_modify_foreign_categories(
    client, user_a, user_b, categories_a
):
    rename_response = await client.patch(
        f"/api/v1/categories/{categories_a['Food']}",
        headers=user_b["headers"],
        json={"name": "Hacked"},
    )
    assert rename_response.status_code == 404

    delete_response = await client.delete(
        f"/api/v1/categories/{categories_a['Food']}",
        headers=user_b["headers"],
    )
    assert delete_response.status_code == 404

    unchanged = await client.get("/api/v1/categories", headers=user_a["headers"])
    assert "Food" in [category["name"] for category in unchanged.json()]


async def test_users_cannot_access_unknown_category_ids(client, user_b):
    response = await client.patch(
        f"/api/v1/categories/{uuid.uuid4()}",
        headers=user_b["headers"],
        json={"name": "Anything"},
    )

    assert response.status_code == 404


async def test_reports_are_user_scoped(
    client, user_a, user_b, categories_a, categories_b, make_expense
):
    await make_expense(user_a["headers"], categories_a["Food"], amount="100.00")
    await make_expense(user_b["headers"], categories_b["Transport"], amount="50.00")

    report_a = await client.get("/api/v1/reports/summary", headers=user_a["headers"])
    report_b = await client.get("/api/v1/reports/summary", headers=user_b["headers"])

    assert report_a.status_code == 200
    assert report_b.status_code == 200
    assert report_a.json()["total"] == pytest.approx(100.00)
    assert report_b.json()["total"] == pytest.approx(50.00)
    assert report_a.json()["count"] == 1
    assert report_b.json()["count"] == 1
