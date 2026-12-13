from datetime import date
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import extract, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.category import Category
from app.models.expense import Expense
from app.models.user import User
from app.schemas.report import CategoryTotal, MonthlyReport, MonthTotal, SummaryReport

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get(
    "/summary",
    response_model=SummaryReport,
    summary="Spending summary with category breakdown",
)
async def summary_report(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    date_from: date | None = None,
    date_to: date | None = None,
) -> SummaryReport:
    filters = [Expense.user_id == current_user.id]
    if date_from:
        filters.append(Expense.expense_date >= date_from)
    if date_to:
        filters.append(Expense.expense_date <= date_to)

    totals = await db.execute(
        select(
            func.coalesce(func.sum(Expense.amount), 0),
            func.count(Expense.id),
        ).where(*filters)
    )
    total, count = totals.one()
    total = Decimal(total)
    average = (total / count) if count else Decimal("0")

    rows = await db.execute(
        select(
            Category.id,
            Category.name,
            func.sum(Expense.amount),
            func.count(Expense.id),
        )
        .join(Category, Expense.category_id == Category.id)
        .where(*filters)
        .group_by(Category.id, Category.name)
        .order_by(func.sum(Expense.amount).desc())
    )

    by_category = [
        CategoryTotal(
            category_id=category_id,
            category_name=name,
            total=category_total,
            count=category_count,
        )
        for category_id, name, category_total, category_count in rows
    ]

    return SummaryReport(
        total=total,
        count=count,
        average=average,
        by_category=by_category,
    )


@router.get(
    "/monthly",
    response_model=MonthlyReport,
    summary="Monthly spending totals for a year",
)
async def monthly_report(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    year: Annotated[int, Query(ge=2000, le=2100)],
) -> MonthlyReport:
    month_expr = extract("month", Expense.expense_date)
    rows = await db.execute(
        select(
            month_expr,
            func.sum(Expense.amount),
            func.count(Expense.id),
        )
        .where(
            Expense.user_id == current_user.id,
            extract("year", Expense.expense_date) == year,
        )
        .group_by(month_expr)
    )

    totals = {int(month): (total, count) for month, total, count in rows}

    months = [
        MonthTotal(
            month=month,
            total=totals.get(month, (Decimal("0"), 0))[0],
            count=totals.get(month, (Decimal("0"), 0))[1],
        )
        for month in range(1, 13)
    ]

    return MonthlyReport(year=year, months=months)
