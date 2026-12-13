"""Seed the database with a demo user and realistic sample expenses.

Usage:
    python -m app.seed
"""

import asyncio
import random
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select

from app.core.security import hash_password
from app.db.base import Base
from app.db.session import AsyncSessionLocal, engine
from app.models.category import Category
from app.models.expense import Expense
from app.models.user import User
from app.services.seed_defaults import seed_default_categories

DEMO_EMAIL = "demo@spendtrack.dev"
DEMO_PASSWORD = "Demo1234!"

DESCRIPTIONS = {
    "Food": [
        "Weekly groceries",
        "Lunch with the team",
        "Coffee beans",
        "Dinner takeout",
        "Farmers market",
    ],
    "Transport": [
        "Fuel refill",
        "Metro card top-up",
        "Ride share to airport",
        "Parking fee",
        "Bike maintenance",
    ],
    "Bills": [
        "Electricity bill",
        "Internet subscription",
        "Mobile plan",
        "Water bill",
        "Streaming service",
    ],
    "Shopping": [
        "Running shoes",
        "Desk lamp",
        "Headphones",
        "Notebook set",
        "Winter jacket",
    ],
    "Other": [
        "Gift for a friend",
        "Pharmacy",
        "Book purchase",
        "Pet supplies",
        "Miscellaneous",
    ],
}


async def seed() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:
        existing = await db.scalar(select(User).where(User.email == DEMO_EMAIL))
        if existing is not None:
            print(f"Demo user already exists: {DEMO_EMAIL} / {DEMO_PASSWORD}")
            return

        user = User(
            email=DEMO_EMAIL,
            hashed_password=hash_password(DEMO_PASSWORD),
        )
        db.add(user)
        await db.flush()
        await seed_default_categories(db, user.id)
        await db.flush()

        categories = list(
            (
                await db.scalars(select(Category).where(Category.user_id == user.id))
            ).all()
        )

        rng = random.Random(42)
        start = date.today() - timedelta(days=180)
        for _ in range(60):
            category = rng.choice(categories)
            expense_date = start + timedelta(days=rng.randint(0, 180))
            amount = Decimal(rng.randint(500, 25000)) / 100
            db.add(
                Expense(
                    user_id=user.id,
                    category_id=category.id,
                    amount=amount,
                    description=rng.choice(DESCRIPTIONS[category.name]),
                    expense_date=expense_date,
                )
            )

        await db.commit()

    await engine.dispose()
    print("Demo data seeded successfully.")
    print(f"  Email:    {DEMO_EMAIL}")
    print(f"  Password: {DEMO_PASSWORD}")


if __name__ == "__main__":
    asyncio.run(seed())
