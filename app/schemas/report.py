import uuid

from pydantic import BaseModel

from app.schemas.common import MoneyOut


class CategoryTotal(BaseModel):
    category_id: uuid.UUID
    category_name: str
    total: MoneyOut
    count: int


class SummaryReport(BaseModel):
    total: MoneyOut
    count: int
    average: MoneyOut
    by_category: list[CategoryTotal]


class MonthTotal(BaseModel):
    month: int
    total: MoneyOut
    count: int


class MonthlyReport(BaseModel):
    year: int
    months: list[MonthTotal]
