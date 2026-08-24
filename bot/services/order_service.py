"""Создание заказов и смена их статуса."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from bot.db.models import Order, OrderItem, OrderStatus
from bot.services.cart_service import CartLine, clear_cart


async def create_order(
    session: AsyncSession,
    *,
    telegram_id: int,
    username: str | None,
    full_name: str,
    phone: str,
    comment: str | None,
    lines: list[CartLine],
) -> Order:
    """Заказ всегда на самовывоз — доставки нет."""
    if not lines:
        raise ValueError("Нельзя оформить заказ с пустой корзиной")

    total = sum(line.subtotal for line in lines)
    order = Order(
        telegram_id=telegram_id,
        username=username,
        full_name=full_name,
        phone=phone,
        comment=comment,
        status=OrderStatus.NEW.value,
        total_amount=total,
    )
    for line in lines:
        order.items.append(
            OrderItem(
                menu_item_id=line.item.id,
                name_snapshot=line.item.name,
                price_snapshot=line.item.price,
                quantity=line.quantity,
            )
        )
    session.add(order)
    await session.commit()
    await session.refresh(order)

    await clear_cart(session, telegram_id)
    return order


async def get_order(session: AsyncSession, order_id: int) -> Order | None:
    result = await session.execute(
        select(Order).options(selectinload(Order.items)).where(Order.id == order_id)
    )
    return result.scalar_one_or_none()


async def set_order_admin_message(session: AsyncSession, order_id: int, chat_id: int, message_id: int) -> None:
    order = await session.get(Order, order_id)
    if order is not None:
        order.admin_chat_id = chat_id
        order.admin_message_id = message_id
        await session.commit()


async def set_order_status(session: AsyncSession, order_id: int, status: OrderStatus) -> Order | None:
    order = await get_order(session, order_id)
    if order is None:
        return None
    order.status = status.value
    await session.commit()
    await session.refresh(order)
    return order


async def get_open_orders(session: AsyncSession, limit: int = 20) -> list[Order]:
    """Заказы, которые ещё не завершены и не отменены — то, за чем нужно следить."""
    result = await session.execute(
        select(Order)
        .options(selectinload(Order.items))
        .where(Order.status.in_([OrderStatus.NEW.value, OrderStatus.ACCEPTED.value, OrderStatus.READY.value]))
        .order_by(Order.created_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


async def get_user_orders(session: AsyncSession, telegram_id: int, limit: int = 10) -> list[Order]:
    result = await session.execute(
        select(Order)
        .options(selectinload(Order.items))
        .where(Order.telegram_id == telegram_id)
        .order_by(Order.created_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


async def get_recent_orders(session: AsyncSession, limit: int = 20) -> list[Order]:
    result = await session.execute(
        select(Order).options(selectinload(Order.items)).order_by(Order.created_at.desc()).limit(limit)
    )
    return list(result.scalars().all())
