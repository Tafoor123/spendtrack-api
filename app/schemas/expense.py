import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import MoneyIn, MoneyOut


class ExpenseCreate(BaseModel):
    amount: MoneyIn
    description: str | None = Field(default=None, max_length=255)
    expense_date: date = Field(default_factory=date.today)
    category_id: uuid.UUID


class ExpenseUpdate(BaseModel):
    amount: MoneyIn | None = None
    description: str | None = Field(default=None, max_length=255)
    expense_date: date | None = None
    category_id: uuid.UUID | None = None


class ExpenseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    amount: MoneyOut
    description: str | None
    expense_date: date
    category_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class ExpenseList(BaseModel):
    items: list[ExpenseRead]
    total: int
    page: int
    page_size: int
    pages: int
