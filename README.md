# SpendTrack API

<p align="center">
  <img src="assets/banner.svg" alt="SpendTrack API — expense tracking REST API" width="100%">
</p>

<p align="center">
  <a href="https://github.com/Tafoor123/spendtrack-api/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/Tafoor123/spendtrack-api/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Python 3.12+" src="https://img.shields.io/badge/python-3.12%2B-3776AB?logo=python&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.168-009688?logo=fastapi&logoColor=white">
  <img alt="SQLAlchemy 2.1" src="https://img.shields.io/badge/SQLAlchemy-2.1-D71F00">
  <img alt="PostgreSQL" src="https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white">
  <img alt="Docker" src="https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white">
  <img alt="Tests" src="https://img.shields.io/badge/tests-41%20passed-brightgreen">
  <img alt="Coverage" src="https://img.shields.io/badge/coverage-97%25-brightgreen">
  <img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-green">
</p>

<p align="center">
  A production-ready <strong>expense tracking REST API</strong> built with FastAPI, async SQLAlchemy 2.0,
  JWT authentication, and a fully tested layered architecture.
</p>

---

## Overview

SpendTrack gives every user a private, secure workspace to record expenses, organize them into categories, and understand their spending through aggregated reports. The project focuses on the things that separate a portfolio demo from a real backend:

- **Security by default** — Argon2 password hashing, signed JWTs, and strict per-user data isolation.
- **Clean architecture** — routers → dependencies → async ORM, with typed request/response schemas.
- **Tested like production code** — 41 tests covering auth, CRUD, filtering, ownership boundaries, and reports at **97% coverage**.
- **Ships anywhere** — one-command Docker Compose stack with PostgreSQL, plus an Alembic migration history.

## Features

| Area | Highlights |
|------|------------|
| Authentication | Registration, OAuth2 password login, JWT access tokens, Argon2 hashing |
| Categories | Per-user categories, five defaults seeded on registration, rename, safe delete |
| Expenses | Full CRUD, date-range/category/amount/text filters, sorting, pagination |
| Reports | Spending summary with category breakdown, 12-month aggregated report |
| API quality | Pydantic v2 validation, typed responses, consistent 401/403/404/409/422 errors |
| Engineering | Async SQLAlchemy, Alembic migrations, pytest + httpx, ruff, GitHub Actions CI |
| Operations | Multi-stage Dockerfile, Compose with PostgreSQL 16, healthchecks, demo seed script |

## Screenshot

<p align="center">
  <img src="assets/swagger-ui.png" alt="SpendTrack interactive API documentation (Swagger UI)" width="90%">
</p>

<p align="center"><em>Auto-generated interactive documentation at <code>/docs</code> — every endpoint is immediately explorable.</em></p>

## Architecture

```mermaid
flowchart LR
    Client["REST client / Swagger UI"]

    subgraph API["FastAPI application"]
        MW["CORS + request logging"]
        Auth["JWT security layer"]
        Routes["/api/v1 routes<br/>auth · users · categories · expenses · reports"]
    end

    subgraph Data["Data layer"]
        ORM["SQLAlchemy 2.0<br/>async ORM"]
        DB[("SQLite (dev)<br/>PostgreSQL (prod)")]
        Migrations["Alembic migrations"]
    end

    Client -->|"HTTP + Bearer token"| MW
    MW --> Auth
    Auth --> Routes
    Routes --> ORM
    ORM --> DB
    Migrations -. "schema evolution" .-> DB
```

## Tech Stack

| Layer | Technology |
|-------|------------|
| Framework | FastAPI 0.168, Uvicorn |
| Data | SQLAlchemy 2.1 (async), Alembic, SQLite / PostgreSQL 16 |
| Validation | Pydantic v2, pydantic-settings |
| Auth | PyJWT (HS256), pwdlib + Argon2, OAuth2 password flow |
| Testing | pytest, pytest-asyncio, httpx, pytest-cov |
| Tooling | ruff, GitHub Actions, Docker, Docker Compose |

## API Reference

All user data endpoints live under `/api/v1` and require a Bearer token except registration and login.

| Method | Endpoint | Description | Auth |
|:------:|----------|-------------|:----:|
| `POST` | `/api/v1/auth/register` | Create an account (seeds 5 default categories) | No |
| `POST` | `/api/v1/auth/login` | OAuth2 password form → JWT access token | No |
| `GET` | `/api/v1/users/me` | Current user profile | Yes |
| `GET` | `/api/v1/categories` | List the user's categories | Yes |
| `POST` | `/api/v1/categories` | Create a category | Yes |
| `PATCH` | `/api/v1/categories/{id}` | Rename a category | Yes |
| `DELETE` | `/api/v1/categories/{id}` | Delete a category without expenses | Yes |
| `GET` | `/api/v1/expenses` | List expenses with filters + pagination | Yes |
| `POST` | `/api/v1/expenses` | Record an expense | Yes |
| `GET` | `/api/v1/expenses/{id}` | Fetch a single expense | Yes |
| `PATCH` | `/api/v1/expenses/{id}` | Partially update an expense | Yes |
| `DELETE` | `/api/v1/expenses/{id}` | Delete an expense | Yes |
| `GET` | `/api/v1/reports/summary` | Totals, average, category breakdown | Yes |
| `GET` | `/api/v1/reports/monthly?year=2025` | Monthly totals for a year | Yes |
| `GET` | `/health` | Liveness probe | No |

**Expense list query parameters:** `date_from`, `date_to`, `category_id`, `q` (description search), `min_amount`, `max_amount`, `sort_by` (`expense_date` / `amount` / `created_at`), `order` (`asc` / `desc`), `page`, `page_size`.

## Quickstart

### Local development

```bash
git clone https://github.com/Tafoor123/spendtrack-api.git
cd spendtrack-api

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements-dev.txt
cp .env.example .env

uvicorn app.main:app --reload
```

The API is now running at **http://localhost:8000**:

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- Health: http://localhost:8000/health

Optional demo data:

```bash
python -m app.seed
# Email:    demo@spendtrack.dev
# Password: Demo1234!
```

### Docker (API + PostgreSQL)

```bash
docker compose up --build
```

Compose starts a PostgreSQL 16 instance, waits for its healthcheck, then launches the API on port `8000`.

### Example request flow

```bash
# 1. Register
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "jane@example.com", "password": "supersecret123"}'

# 2. Login and store the token
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -d "username=jane@example.com&password=supersecret123" \
  | python -c "import sys, json; print(json.load(sys.stdin)['access_token'])")

# 3. Create an expense (use a category id from GET /api/v1/categories)
curl -X POST http://localhost:8000/api/v1/expenses \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"amount": 42.75, "category_id": "<category-id>", "expense_date": "2025-12-01", "description": "Groceries"}'

# 4. Read the spending summary
curl http://localhost:8000/api/v1/reports/summary -H "Authorization: Bearer $TOKEN"
```

Sample summary response:

```json
{
  "total": 176.0,
  "count": 3,
  "average": 58.67,
  "by_category": [
    {
      "category_id": "0a5f...",
      "category_name": "Food",
      "total": 150.25,
      "count": 2
    }
  ]
}
```

## Testing & Quality

```bash
pytest --cov=app --cov-report=term-missing   # 41 tests, 97% coverage
ruff check .                                  # lint
ruff format --check .                         # formatting
```

The suite covers:

- Registration, duplicate-email conflicts, password rules, login failures, token-protected routes
- Default category seeding, uniqueness, rename and safe-delete rules
- Expense CRUD, validation errors, filtering, sorting, pagination
- **Ownership isolation** — users receive `404` when touching another user's resources
- Report correctness and date/year filtering

The same commands run on every push through **GitHub Actions** (`.github/workflows/ci.yml`).

## Project Structure

```
spendtrack-api/
├── app/
│   ├── main.py                 # App factory, middleware, lifespan
│   ├── seed.py                 # Demo data seeder
│   ├── core/
│   │   ├── config.py           # Pydantic settings
│   │   └── security.py         # Argon2 hashing + JWT helpers
│   ├── db/
│   │   ├── base.py             # Declarative base
│   │   └── session.py          # Async engine + session dependency
│   ├── models/                 # SQLAlchemy models (users, categories, expenses)
│   ├── schemas/                # Pydantic request/response schemas
│   ├── services/               # Default category seeding
│   └── api/
│       ├── deps.py             # get_db, get_current_user
│       └── v1/                 # auth, users, categories, expenses, reports
├── alembic/                    # Migration environment + initial revision
├── tests/                      # 41 API tests
├── assets/                     # README banner + Swagger screenshot
├── .github/workflows/ci.yml
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── requirements-dev.txt
└── pyproject.toml
```

## Configuration

Copy `.env.example` to `.env` and adjust as needed:

| Variable | Default | Description |
|----------|---------|-------------|
| `APP_NAME` | `SpendTrack API` | Title shown in OpenAPI docs |
| `ENVIRONMENT` | `development` | Environment label |
| `DEBUG` | `false` | SQL echo logging |
| `SECRET_KEY` | dev placeholder | **Change in production** (e.g. `openssl rand -hex 32`) |
| `ALGORITHM` | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Token lifetime |
| `DATABASE_URL` | `sqlite+aiosqlite:///./spendtrack.db` | SQLAlchemy async URL |
| `CORS_ORIGINS` | `["*"]` | JSON list of allowed origins |

## Production Notes

- The app creates missing tables at startup for a frictionless first run; for real deployments use Alembic as the source of truth:

  ```bash
  alembic upgrade head
  ```

- Use PostgreSQL (`postgresql+asyncpg://...`) and a strong `SECRET_KEY`.
- Run behind a reverse proxy with TLS; keep `/docs` public or protect it as needed.

## Roadmap

- [ ] Refresh tokens and token revocation
- [ ] Monthly budgets with threshold alerts
- [ ] CSV import / export
- [ ] Rate limiting (slowapi)
- [ ] Cursor-based pagination for large datasets
- [ ] Prometheus metrics and structured JSON logs

## Author

**Muhammad Taifoor** — [@Tafoor123](https://github.com/Tafoor123)

If you found this project useful or learned something from it, a star is appreciated.

## License

Released under the [MIT License](LICENSE).
