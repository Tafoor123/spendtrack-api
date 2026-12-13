import pytest


async def test_summary_report(client, user_a, categories_a, make_expense):
    await make_expense(
        user_a["headers"],
        categories_a["Food"],
        amount="100.00",
        expense_date="2025-01-10",
    )
    await make_expense(
        user_a["headers"],
        categories_a["Food"],
        amount="50.25",
        expense_date="2025-01-15",
    )
    await make_expense(
        user_a["headers"],
        categories_a["Transport"],
        amount="25.75",
        expense_date="2025-02-01",
    )

    response = await client.get("/api/v1/reports/summary", headers=user_a["headers"])

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == pytest.approx(176.00)
    assert data["count"] == 3
    assert data["average"] == pytest.approx(176.00 / 3)

    by_category = {item["category_name"]: item for item in data["by_category"]}
    assert by_category["Food"]["total"] == pytest.approx(150.25)
    assert by_category["Food"]["count"] == 2
    assert by_category["Transport"]["total"] == pytest.approx(25.75)


async def test_summary_report_date_filter(client, user_a, categories_a, make_expense):
    await make_expense(
        user_a["headers"],
        categories_a["Food"],
        amount="100.00",
        expense_date="2025-01-10",
    )
    await make_expense(
        user_a["headers"],
        categories_a["Food"],
        amount="25.00",
        expense_date="2025-02-10",
    )

    response = await client.get(
        "/api/v1/reports/summary",
        headers=user_a["headers"],
        params={"date_from": "2025-02-01"},
    )

    assert response.status_code == 200
    assert response.json()["total"] == pytest.approx(25.00)
    assert response.json()["count"] == 1


async def test_monthly_report(client, user_a, categories_a, make_expense):
    await make_expense(
        user_a["headers"],
        categories_a["Food"],
        amount="100.00",
        expense_date="2025-01-10",
    )
    await make_expense(
        user_a["headers"],
        categories_a["Food"],
        amount="50.00",
        expense_date="2025-01-20",
    )
    await make_expense(
        user_a["headers"],
        categories_a["Bills"],
        amount="25.00",
        expense_date="2025-02-05",
    )

    response = await client.get(
        "/api/v1/reports/monthly",
        headers=user_a["headers"],
        params={"year": 2025},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["year"] == 2025
    assert len(data["months"]) == 12

    months = {month["month"]: month for month in data["months"]}
    assert months[1]["total"] == pytest.approx(150.00)
    assert months[1]["count"] == 2
    assert months[2]["total"] == pytest.approx(25.00)
    assert months[2]["count"] == 1
    assert months[3]["total"] == pytest.approx(0)
    assert months[3]["count"] == 0


async def test_monthly_report_without_data(client, user_a):
    response = await client.get(
        "/api/v1/reports/monthly",
        headers=user_a["headers"],
        params={"year": 2030},
    )

    assert response.status_code == 200
    assert all(month["total"] == 0 for month in response.json()["months"])
    assert all(month["count"] == 0 for month in response.json()["months"])
