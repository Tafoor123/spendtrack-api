import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.category import Category

DEFAULT_CATEGORIES = ["Food", "Transport", "Bills", "Shopping", "Other"]


async def seed_default_categories(
    db: AsyncSession, user_id: uuid.UUID
) -> list[Category]:
    categories = [
        Category(user_id=user_id, name=name, is_default=True)
        for name in DEFAULT_CATEGORIES
    ]
    db.add_all(categories)
    return categories
