from collections.abc import AsyncGenerator, Callable

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.api.deps import get_db
from app.db.base import Base
from app.main import app
from tests.constants import USER_A, USER_B


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session

    await engine.dispose()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client
    app.dependency_overrides.clear()


async def register_user(
    client: AsyncClient, email: str, password: str = "password123"
) -> dict:
    response = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password},
    )
    assert response.status_code == 201, response.text
    return response.json()


async def login_user(
    client: AsyncClient, email: str, password: str = "password123"
) -> dict[str, str]:
    response = await client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": password},
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


async def _build_user(client: AsyncClient, credentials: dict) -> dict:
    await register_user(client, credentials["email"], credentials["password"])
    headers = await login_user(client, credentials["email"], credentials["password"])
    response = await client.get("/api/v1/users/me", headers=headers)
    assert response.status_code == 200
    return {**response.json(), "headers": headers}


@pytest_asyncio.fixture
async def user_a(client: AsyncClient) -> dict:
    return await _build_user(client, USER_A)


@pytest_asyncio.fixture
async def user_b(client: AsyncClient) -> dict:
    return await _build_user(client, USER_B)


async def _get_categories(client: AsyncClient, headers: dict) -> dict[str, str]:
    response = await client.get("/api/v1/categories", headers=headers)
    assert response.status_code == 200
    return {category["name"]: category["id"] for category in response.json()}


@pytest_asyncio.fixture
async def categories_a(client: AsyncClient, user_a: dict) -> dict[str, str]:
    return await _get_categories(client, user_a["headers"])


@pytest_asyncio.fixture
async def categories_b(client: AsyncClient, user_b: dict) -> dict[str, str]:
    return await _get_categories(client, user_b["headers"])


@pytest_asyncio.fixture
async def make_expense(client: AsyncClient) -> Callable:
    async def _make_expense(
        headers: dict,
        category_id: str,
        amount: str = "25.00",
        expense_date: str = "2025-03-15",
        description: str = "Sample expense",
    ) -> dict:
        response = await client.post(
            "/api/v1/expenses",
            headers=headers,
            json={
                "amount": amount,
                "category_id": category_id,
                "expense_date": expense_date,
                "description": description,
            },
        )
        assert response.status_code == 201, response.text
        return response.json()

    return _make_expense
