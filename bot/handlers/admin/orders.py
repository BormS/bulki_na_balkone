"""Обработка заказов в админ-чате: смена статуса, список открытых заказов."""
from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.config import config
from bot.db.models import OrderStatus, STATUS_LABELS
from bot.keyboards.admin import order_status_keyboard
from bot.services.order_service import get_open_orders, get_order, set_order_status
from bot.utils.formatting import format_order_for_admin

router = Router(name="admin_orders")
logger = logging.getLogger(__name__)

_ACTION_TO_STATUS = {
    "accept": OrderStatus.ACCEPTED,
    "ready": OrderStatus.READY,
    "complete": OrderStatus.COMPLETED,
    "cancel": OrderStatus.CANCELLED,
}

_USER_STATUS_MESSAGE = {
    OrderStatus.ACCEPTED: "👨‍🍳 Ваш заказ #{id} приняли и уже готовят.",
    OrderStatus.READY: "📦 Ваш заказ #{id} готов! Можно забирать.",
    OrderStatus.COMPLETED: "✅ Заказ #{id} выдан. Спасибо за заказ! 🥐",
    OrderStatus.CANCELLED: "❌ Ваш заказ #{id} отменён. Если это неожиданно — напишите нам.",
}


def _is_authorized(callback: CallbackQuery) -> bool:
    if callback.message is not None and callback.message.chat.id == config.admin_chat_id:
        return True
    return callback.from_user is not None and callback.from_user.id in config.admin_user_ids


@router.callback_query(F.data.startswith("order:"))
async def handle_order_action(callback: CallbackQuery, session: AsyncSession) -> None:
    if not _is_authorized(callback):
        await callback.answer("Недостаточно прав.", show_alert=True)
        return

    try:
        _, order_id_raw, action = callback.data.split(":")
        order_id = int(order_id_raw)
    except ValueError:
        await callback.answer("Некорректные данные кнопки.", show_alert=True)
        return

    new_status = _ACTION_TO_STATUS.get(action)
    if new_status is None:
        await callback.answer("Неизвестное действие.", show_alert=True)
        return

    order = await get_order(session, order_id)
    if order is None:
        await callback.answer("Заказ не найден.", show_alert=True)
        return

    if order.status in (OrderStatus.COMPLETED.value, OrderStatus.CANCELLED.value):
        await callback.answer("Этот заказ уже завершён.", show_alert=True)
        return

    order = await set_order_status(session, order_id, new_status)
    await callback.answer(f"Статус обновлён: {STATUS_LABELS[new_status]}")

    await callback.message.edit_text(
        format_order_for_admin(order),
        reply_markup=order_status_keyboard(order.id, order.status),
    )

    # Сообщаем клиенту о смене статуса. Если не получилось (пользователь заблокировал
    # бота и т.п.) — это не должно ломать работу с заказом в админ-чате.
    user_text_template = _USER_STATUS_MESSAGE.get(new_status)
    if user_text_template:
        try:
            await callback.bot.send_message(order.telegram_id, user_text_template.format(id=order.id))
        except Exception:
            logger.warning("Не удалось уведомить пользователя %s о смене статуса заказа #%s", order.telegram_id, order.id)


@router.message(Command("orders"))
async def cmd_orders(message: Message, session: AsyncSession) -> None:
    if message.chat.id != config.admin_chat_id and message.from_user.id not in config.admin_user_ids:
        return  # Тихо игнорируем — это не админ

    orders = await get_open_orders(session)
    if not orders:
        await message.answer("Открытых заказов нет 🎉")
        return

    for order in orders:
        await message.answer(
            format_order_for_admin(order),
            reply_markup=order_status_keyboard(order.id, order.status),
        )
