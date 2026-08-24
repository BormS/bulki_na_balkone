"""Клавиатуры админ-части (управление статусом заказа в админ-чате)."""
from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bot.db.models import OrderStatus


def order_status_keyboard(order_id: int, status: str) -> InlineKeyboardMarkup | None:
    if status == OrderStatus.NEW.value:
        rows = [
            [
                InlineKeyboardButton(text="✅ Принять", callback_data=f"order:{order_id}:accept"),
                InlineKeyboardButton(text="❌ Отменить", callback_data=f"order:{order_id}:cancel"),
            ]
        ]
    elif status == OrderStatus.ACCEPTED.value:
        rows = [
            [
                InlineKeyboardButton(text="📦 Можно забирать", callback_data=f"order:{order_id}:ready"),
                InlineKeyboardButton(text="❌ Отменить", callback_data=f"order:{order_id}:cancel"),
            ]
        ]
    elif status == OrderStatus.READY.value:
        rows = [[InlineKeyboardButton(text="✅ Заказ выполнен", callback_data=f"order:{order_id}:complete")]]
    else:
        return None
    return InlineKeyboardMarkup(inline_keyboard=rows)
