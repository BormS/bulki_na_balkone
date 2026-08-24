"""Корзина хранится в БД (таблица cart_items), а не в памяти процесса —
это значит, что при перезапуске бота содержимое корзины пользователя не теряется."""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from bot.db.models import CartItem, MenuItem


@dataclass
class CartLine:
    item: MenuItem
    quantity: int

    @property
    def subtotal(self) -> float:
        return float(self.item.price) * self.quantity


async def get_cart(session: AsyncSession, telegram_id: int) -> list[CartLine]:
    result = await session.execute(
        select(CartItem)
        .options(selectinload(CartItem.menu_item))
        .where(CartItem.telegram_id == telegram_id)
    )
    lines = []
    for cart_item in result.scalars().all():
        if cart_item.menu_item is None:
            continue
        lines.append(CartLine(item=cart_item.menu_item, quantity=cart_item.quantity))
    return lines


async def cart_total(session: AsyncSession, telegram_id: int) -> float:
    lines = await get_cart(session, telegram_id)
    return sum(line.subtotal for line in lines)


async def add_to_cart(session: AsyncSession, telegram_id: int, item_id: int, quantity: int = 1) -> None:
    result = await session.execute(
        select(CartItem).where(CartItem.telegram_id == telegram_id, CartItem.menu_item_id == item_id)
    )
    cart_item = result.scalar_one_or_none()
    if cart_item is None:
        cart_item = CartItem(telegram_id=telegram_id, menu_item_id=item_id, quantity=quantity)
        session.add(cart_item)
    else:
        cart_item.quantity += quantity
    await session.commit()


async def set_quantity(session: AsyncSession, telegram_id: int, item_id: int, quantity: int) -> None:
    if quantity <= 0:
        await remove_from_cart(session, telegram_id, item_id)
        return
    result = await session.execute(
        select(CartItem).where(CartItem.telegram_id == telegram_id, CartItem.menu_item_id == item_id)
    )
    cart_item = result.scalar_one_or_none()
    if cart_item is not None:
        cart_item.quantity = quantity
        await session.commit()


async def remove_from_cart(session: AsyncSession, telegram_id: int, item_id: int) -> None:
    await session.execute(
        delete(CartItem).where(CartItem.telegram_id == telegram_id, CartItem.menu_item_id == item_id)
    )
    await session.commit()


async def clear_cart(session: AsyncSession, telegram_id: int) -> None:
    await session.execute(delete(CartItem).where(CartItem.telegram_id == telegram_id))
    await session.commit()
