"""Управление меню: перезагрузка из data/menu_seed.json и вкл/выкл позиций.

Полноценного визуального редактора меню в v1 нет — добавлять новые позиции
проще всего правкой data/menu_seed.json и командой /menu_reload (см. README).
А включать/выключать позиции «нет в наличии сегодня» можно прямо в боте.
"""
from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.db.seed import reload_menu_from_file
from bot.middlewares.admin_only import IsAdminUser
from bot.services.menu_service import get_all_items, get_item

router = Router(name="admin_menu")
router.message.filter(IsAdminUser())


def _items_management_keyboard(items) -> InlineKeyboardMarkup:
    rows = []
    for item in items:
        mark = "✅" if item.is_available else "🚫"
        rows.append(
            [InlineKeyboardButton(text=f"{mark} {item.category.name} / {item.name}", callback_data=f"toggle_item:{item.id}")]
        )
    return InlineKeyboardMarkup(inline_keyboard=rows or [[InlineKeyboardButton(text="Меню пусто", callback_data="noop")]])


@router.message(Command("menu_reload"))
async def cmd_menu_reload(message: Message, session: AsyncSession) -> None:
    try:
        categories_count, items_count = await reload_menu_from_file(session)
    except FileNotFoundError:
        await message.answer("Файл data/menu_seed.json не найден на сервере.")
        return
    except Exception as exc:  # noqa: BLE001 - хотим показать админу причину
        await message.answer(f"Не удалось обновить меню: {exc}")
        return

    await message.answer(f"Меню обновлено: {categories_count} категорий, {items_count} позиций.")


@router.message(Command("items"))
async def cmd_items(message: Message, session: AsyncSession) -> None:
    items = await get_all_items(session)
    await message.answer(
        "Нажмите на позицию, чтобы включить/выключить её в меню:",
        reply_markup=_items_management_keyboard(items),
    )


@router.callback_query(F.data.startswith("toggle_item:"), IsAdminUser())
async def cb_toggle_item(callback: CallbackQuery, session: AsyncSession) -> None:
    item_id = int(callback.data.split(":", 1)[1])
    item = await get_item(session, item_id)
    if item is None:
        await callback.answer("Позиция не найдена.", show_alert=True)
        return

    item.is_available = not item.is_available
    await session.commit()

    items = await get_all_items(session)
    await callback.message.edit_reply_markup(reply_markup=_items_management_keyboard(items))
    await callback.answer("Обновлено: " + ("в наличии" if item.is_available else "нет в наличии"))
