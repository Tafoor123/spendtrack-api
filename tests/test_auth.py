from tests.constants import USER_A


async def test_health_check(client):
    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


async def test_root_returns_service_info(client):
    response = await client.get("/")

    assert response.status_code == 200
    assert response.json()["docs"] == "/docs"


async def test_register_user(client):
    response = await client.post(
        "/api/v1/auth/register",
        json={"email": "carol@example.com", "password": "password123"},
    )

    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "carol@example.com"
    assert data["is_active"] is True
    assert "id" in data
    assert "hashed_password" not in data


async def test_register_duplicate_email_returns_conflict(client, user_a):
    response = await client.post(
        "/api/v1/auth/register",
        json={"email": USER_A["email"], "password": "password123"},
    )

    assert response.status_code == 409


async def test_register_invalid_email_returns_422(client):
    response = await client.post(
        "/api/v1/auth/register",
        json={"email": "not-an-email", "password": "password123"},
    )

    assert response.status_code == 422


async def test_register_short_password_returns_422(client):
    response = await client.post(
        "/api/v1/auth/register",
        json={"email": "short@example.com", "password": "short"},
    )

    assert response.status_code == 422


async def test_login_returns_bearer_token(client, user_a):
    response = await client.post(
        "/api/v1/auth/login",
        data={"username": USER_A["email"], "password": USER_A["password"]},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["token_type"] == "bearer"
    assert data["access_token"]


async def test_login_wrong_password_returns_401(client, user_a):
    response = await client.post(
        "/api/v1/auth/login",
        data={"username": USER_A["email"], "password": "wrong-password"},
    )

    assert response.status_code == 401


async def test_login_unknown_email_returns_401(client):
    response = await client.post(
        "/api/v1/auth/login",
        data={"username": "ghost@example.com", "password": "password123"},
    )

    assert response.status_code == 401


async def test_me_requires_authentication(client):
    response = await client.get("/api/v1/users/me")

    assert response.status_code == 401


async def test_me_returns_current_user(client, user_a):
    response = await client.get("/api/v1/users/me", headers=user_a["headers"])

    assert response.status_code == 200
    assert response.json()["email"] == USER_A["email"]
    assert response.json()["id"] == user_a["id"]
