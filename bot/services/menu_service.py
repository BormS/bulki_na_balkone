"""Чтение меню из БД."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from bot.db.models import Category, MenuItem


async def get_categories(session: AsyncSession) -> list[Category]:
    result = await session.execute(select(Category).order_by(Category.sort_order))
    return list(result.scalars().all())


async def get_category(session: AsyncSession, category_id: int) -> Category | None:
    return await session.get(Category, category_id)


async def get_items_in_category(session: AsyncSession, category_id: int, only_available: bool = True) -> list[MenuItem]:
    stmt = select(MenuItem).where(MenuItem.category_id == category_id).order_by(MenuItem.sort_order)
    if only_available:
        stmt = stmt.where(MenuItem.is_available.is_(True))
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_item(session: AsyncSession, item_id: int) -> MenuItem | None:
    return await session.get(MenuItem, item_id)


async def get_all_items(session: AsyncSession) -> list[MenuItem]:
    result = await session.execute(
        select(MenuItem).options(selectinload(MenuItem.category)).order_by(MenuItem.category_id, MenuItem.sort_order)
    )
    return list(result.scalars().all())
