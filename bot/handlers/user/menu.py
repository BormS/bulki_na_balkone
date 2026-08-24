from aiogram import F, Router
from aiogram.types import CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards.user import categories_keyboard, item_card_keyboard, items_keyboard
from bot.services.menu_service import get_categories, get_category, get_item, get_items_in_category
from bot.utils.formatting import format_price

router = Router(name="user_menu")


@router.callback_query(F.data == "menu_back")
async def show_categories(callback: CallbackQuery, session: AsyncSession) -> None:
    categories = await get_categories(session)
    await callback.message.edit_text("Меню:", reply_markup=categories_keyboard(categories))
    await callback.answer()


@router.callback_query(F.data.startswith("cat:"))
async def show_category_items(callback: CallbackQuery, session: AsyncSession) -> None:
    category_id = int(callback.data.split(":", 1)[1])
    category = await get_category(session, category_id)
    if category is None:
        await callback.answer("Категория не найдена, возможно, её удалили.", show_alert=True)
        return

    items = await get_items_in_category(session, category_id)
    if not items:
        await callback.message.edit_text(
            f"{category.name}\n\nВ этой категории сейчас пусто, загляните позже 🙂",
            reply_markup=items_keyboard(items, category_id),
        )
        await callback.answer()
        return

    await callback.message.edit_text(f"{category.name}:", reply_markup=items_keyboard(items, category_id))
    await callback.answer()


@router.callback_query(F.data.startswith("item:"))
async def show_item_card(callback: CallbackQuery, session: AsyncSession) -> None:
    item_id = int(callback.data.split(":", 1)[1])
    item = await get_item(session, item_id)
    if item is None or not item.is_available:
        await callback.answer("Этой позиции уже нет в меню.", show_alert=True)
        return

    text = f"<b>{item.name}</b>\n{item.description}\n\nЦена: {format_price(float(item.price))}"
    await callback.message.edit_text(text, reply_markup=item_card_keyboard(item, item.category_id))
    await callback.answer()


@router.callback_query(F.data == "noop")
async def noop(callback: CallbackQuery) -> None:
    await callback.answer()
