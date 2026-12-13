import math
import uuid
from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.api.v1.categories import get_owned_category
from app.db.session import get_db
from app.models.expense import Expense
from app.models.user import User
from app.schemas.expense import ExpenseCreate, ExpenseList, ExpenseRead, ExpenseUpdate

router = APIRouter(prefix="/expenses", tags=["Expenses"])

SORT_COLUMNS = {
    "expense_date": Expense.expense_date,
    "amount": Expense.amount,
    "created_at": Expense.created_at,
}


@router.get("", response_model=ExpenseList, summary="List and filter expenses")
async def list_expenses(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    date_from: date | None = None,
    date_to: date | None = None,
    category_id: uuid.UUID | None = None,
    q: Annotated[str | None, Query(max_length=255)] = None,
    min_amount: Annotated[Decimal | None, Query(ge=0)] = None,
    max_amount: Annotated[Decimal | None, Query(ge=0)] = None,
    sort_by: Literal["expense_date", "amount", "created_at"] = "expense_date",
    order: Literal["asc", "desc"] = "desc",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> ExpenseList:
    if date_from and date_to and date_from > date_to:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="date_from cannot be after date_to",
        )
    if min_amount is not None and max_amount is not None and min_amount > max_amount:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="min_amount cannot be greater than max_amount",
        )
    if category_id is not None:
        await get_owned_category(db, current_user.id, category_id)

    filters = [Expense.user_id == current_user.id]
    if date_from:
        filters.append(Expense.expense_date >= date_from)
    if date_to:
        filters.append(Expense.expense_date <= date_to)
    if category_id:
        filters.append(Expense.category_id == category_id)
    if q:
        filters.append(or_(Expense.description.ilike(f"%{q}%")))
    if min_amount is not None:
        filters.append(Expense.amount >= min_amount)
    if max_amount is not None:
        filters.append(Expense.amount <= max_amount)

    total = await db.scalar(select(func.count(Expense.id)).where(*filters)) or 0

    sort_column = SORT_COLUMNS[sort_by]
    ordering = desc(sort_column) if order == "desc" else asc(sort_column)

    result = await db.scalars(
        select(Expense)
        .where(*filters)
        .order_by(ordering)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )

    return ExpenseList(
        items=list(result.all()),
        total=total,
        page=page,
        page_size=page_size,
        pages=math.ceil(total / page_size) if total else 0,
    )


@router.post(
    "",
    response_model=ExpenseRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create an expense",
)
async def create_expense(
    payload: ExpenseCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Expense:
    await get_owned_category(db, current_user.id, payload.category_id)

    expense = Expense(
        user_id=current_user.id,
        category_id=payload.category_id,
        amount=payload.amount,
        description=payload.description,
        expense_date=payload.expense_date,
    )
    db.add(expense)
    await db.commit()
    await db.refresh(expense)
    return expense


async def get_owned_expense(
    db: AsyncSession, user_id: uuid.UUID, expense_id: uuid.UUID
) -> Expense:
    expense = await db.scalar(
        select(Expense).where(Expense.id == expense_id, Expense.user_id == user_id)
    )
    if expense is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Expense not found",
        )
    return expense


@router.get("/{expense_id}", response_model=ExpenseRead, summary="Get an expense")
async def read_expense(
    expense_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Expense:
    return await get_owned_expense(db, current_user.id, expense_id)


@router.patch("/{expense_id}", response_model=ExpenseRead, summary="Update an expense")
async def update_expense(
    expense_id: uuid.UUID,
    payload: ExpenseUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Expense:
    expense = await get_owned_expense(db, current_user.id, expense_id)

    data = payload.model_dump(exclude_unset=True)
    if "category_id" in data and data["category_id"] is not None:
        await get_owned_category(db, current_user.id, data["category_id"])

    for field, value in data.items():
        if value is not None:
            setattr(expense, field, value)

    await db.commit()
    await db.refresh(expense)
    return expense


@router.delete(
    "/{expense_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an expense",
)
async def delete_expense(
    expense_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    expense = await get_owned_expense(db, current_user.id, expense_id)
    await db.delete(expense)
    await db.commit()
