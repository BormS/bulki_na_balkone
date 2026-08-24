"""Клавиатуры пользовательской части."""
from __future__ import annotations

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)

from bot.db.models import Category, MenuItem
from bot.services.cart_service import CartLine
from bot.utils.formatting import format_price


def categories_keyboard(categories: list[Category]) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=c.name, callback_data=f"cat:{c.id}")] for c in categories]
    if not rows:
        rows = [[InlineKeyboardButton(text="Меню пока пусто", callback_data="noop")]]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def items_keyboard(items: list[MenuItem], category_id: int) -> InlineKeyboardMarkup:
    rows = []
    for item in items:
        rows.append(
            [InlineKeyboardButton(text=f"{item.name} — {format_price(float(item.price))}", callback_data=f"item:{item.id}")]
        )
    rows.append([InlineKeyboardButton(text="⬅️ Категории", callback_data="menu_back")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def item_card_keyboard(item: MenuItem, category_id: int) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text="➕ В корзину", callback_data=f"cart_add:{item.id}")],
        [InlineKeyboardButton(text="⬅️ Назад к меню", callback_data=f"cat:{category_id}")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def cart_keyboard(lines: list[CartLine]) -> InlineKeyboardMarkup:
    rows = []
    for line in lines:
        rows.append(
            [
                InlineKeyboardButton(text=f"{line.item.name} ({line.quantity})", callback_data="noop"),
                InlineKeyboardButton(text="➖", callback_data=f"cart_dec:{line.item.id}"),
                InlineKeyboardButton(text="➕", callback_data=f"cart_inc:{line.item.id}"),
                InlineKeyboardButton(text="🗑", callback_data=f"cart_rm:{line.item.id}"),
            ]
        )
    if lines:
        rows.append([InlineKeyboardButton(text="✅ Оформить заказ", callback_data="checkout_start")])
        rows.append([InlineKeyboardButton(text="🗑 Очистить корзину", callback_data="cart_clear")])
    rows.append([InlineKeyboardButton(text="🍞 В меню", callback_data="menu_back")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def contact_request_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="📱 Поделиться номером", request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def remove_reply_keyboard() -> ReplyKeyboardRemove:
    return ReplyKeyboardRemove()


def skip_comment_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="Без комментария", callback_data="comment_skip")]])


def confirm_order_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Подтвердить заказ", callback_data="checkout_confirm")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data="checkout_cancel")],
        ]
    )
