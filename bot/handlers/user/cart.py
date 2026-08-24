from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards.user import cart_keyboard
from bot.services.cart_service import add_to_cart, get_cart, remove_from_cart, set_quantity, clear_cart
from bot.services.menu_service import get_item
from bot.utils.formatting import format_cart

router = Router(name="user_cart")


async def _show_cart(target_message: Message, session: AsyncSession, telegram_id: int, edit: bool) -> None:
    lines = await get_cart(session, telegram_id)
    text = format_cart(lines)
    keyboard = cart_keyboard(lines)
    if edit:
        await target_message.edit_text(text, reply_markup=keyboard)
    else:
        await target_message.answer(text, reply_markup=keyboard)


@router.message(Command("cart"))
async def cmd_cart(message: Message, session: AsyncSession) -> None:
    await _show_cart(message, session, message.from_user.id, edit=False)


@router.callback_query(F.data == "cart_view")
async def cb_cart_view(callback: CallbackQuery, session: AsyncSession) -> None:
    await _show_cart(callback.message, session, callback.from_user.id, edit=True)
    await callback.answer()


@router.callback_query(F.data.startswith("cart_add:"))
async def cb_cart_add(callback: CallbackQuery, session: AsyncSession) -> None:
    item_id = int(callback.data.split(":", 1)[1])
    item = await get_item(session, item_id)
    if item is None or not item.is_available:
        await callback.answer("Этой позиции уже нет в меню.", show_alert=True)
        return
    await add_to_cart(session, callback.from_user.id, item_id)
    await callback.answer(f"«{item.name}» добавлена в корзину 🛒")


@router.callback_query(F.data.startswith("cart_inc:"))
async def cb_cart_inc(callback: CallbackQuery, session: AsyncSession) -> None:
    item_id = int(callback.data.split(":", 1)[1])
    await add_to_cart(session, callback.from_user.id, item_id, quantity=1)
    await _show_cart(callback.message, session, callback.from_user.id, edit=True)
    await callback.answer()


@router.callback_query(F.data.startswith("cart_dec:"))
async def cb_cart_dec(callback: CallbackQuery, session: AsyncSession) -> None:
    item_id = int(callback.data.split(":", 1)[1])
    lines = await get_cart(session, callback.from_user.id)
    current = next((line.quantity for line in lines if line.item.id == item_id), 0)
    await set_quantity(session, callback.from_user.id, item_id, current - 1)
    await _show_cart(callback.message, session, callback.from_user.id, edit=True)
    await callback.answer()


@router.callback_query(F.data.startswith("cart_rm:"))
async def cb_cart_remove(callback: CallbackQuery, session: AsyncSession) -> None:
    item_id = int(callback.data.split(":", 1)[1])
    await remove_from_cart(session, callback.from_user.id, item_id)
    await _show_cart(callback.message, session, callback.from_user.id, edit=True)
    await callback.answer("Удалено из корзины")


@router.callback_query(F.data == "cart_clear")
async def cb_cart_clear(callback: CallbackQuery, session: AsyncSession) -> None:
    await clear_cart(session, callback.from_user.id)
    await _show_cart(callback.message, session, callback.from_user.id, edit=True)
    await callback.answer("Корзина очищена")
