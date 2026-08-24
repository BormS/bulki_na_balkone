import logging

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.config import config
from bot.keyboards.user import (
    confirm_order_keyboard,
    contact_request_keyboard,
    remove_reply_keyboard,
    skip_comment_keyboard,
)
from bot.keyboards.admin import order_status_keyboard
from bot.services.cart_service import get_cart
from bot.services.order_service import create_order, get_user_orders, set_order_admin_message
from bot.states.checkout import Checkout
from bot.utils.formatting import format_cart, format_order_for_admin, format_order_for_user

router = Router(name="user_checkout")
logger = logging.getLogger(__name__)


@router.callback_query(F.data == "checkout_start")
async def checkout_start(callback: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    lines = await get_cart(session, callback.from_user.id)
    if not lines:
        await callback.answer("Корзина пуста — сначала добавьте что-нибудь из меню 🙂", show_alert=True)
        return

    await callback.answer()
    await callback.message.answer(
        f"{format_cart(lines)}\n\nКак вас зовут? Напишите имя для заказа."
    )
    await state.set_state(Checkout.waiting_name)


@router.message(Checkout.waiting_name, F.text)
async def checkout_name(message: Message, state: FSMContext) -> None:
    name = message.text.strip()
    if not name:
        await message.answer("Имя не может быть пустым, напишите, пожалуйста, ещё раз.")
        return
    await state.update_data(full_name=name)
    await message.answer(
        "Спасибо! Теперь укажите телефон для связи — можно нажать кнопку ниже "
        "или написать номер вручную.",
        reply_markup=contact_request_keyboard(),
    )
    await state.set_state(Checkout.waiting_phone)


@router.message(Checkout.waiting_phone, F.contact)
async def checkout_phone_contact(message: Message, state: FSMContext) -> None:
    await state.update_data(phone=message.contact.phone_number)
    await _ask_comment(message, state)


@router.message(Checkout.waiting_phone, F.text)
async def checkout_phone_text(message: Message, state: FSMContext) -> None:
    phone = message.text.strip()
    if len(phone) < 5:
        await message.answer("Похоже, это не похоже на номер телефона. Попробуйте ещё раз.")
        return
    await state.update_data(phone=phone)
    await _ask_comment(message, state)


async def _ask_comment(message: Message, state: FSMContext) -> None:
    await message.answer(
        "Записал 👍 Хотите что-то добавить к заказу (например, время самовывоза)?",
        reply_markup=remove_reply_keyboard(),
    )
    await message.answer("Напишите комментарий или нажмите кнопку, если он не нужен:", reply_markup=skip_comment_keyboard())
    await state.set_state(Checkout.waiting_comment)


@router.callback_query(Checkout.waiting_comment, F.data == "comment_skip")
async def checkout_comment_skip(callback: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    await state.update_data(comment=None)
    await callback.answer()
    await _show_confirmation(callback.message, state, session)


@router.message(Checkout.waiting_comment, F.text)
async def checkout_comment_text(message: Message, state: FSMContext, session: AsyncSession) -> None:
    await state.update_data(comment=message.text.strip())
    await _show_confirmation(message, state, session)


async def _show_confirmation(message: Message, state: FSMContext, session: AsyncSession) -> None:
    data = await state.get_data()
    telegram_id = message.chat.id
    lines = await get_cart(session, telegram_id)
    if not lines:
        await message.answer("Корзина оказалась пустой, оформление отменено.")
        await state.clear()
        return

    text = (
        f"Проверьте заказ:\n\n"
        f"{format_cart(lines)}\n\n"
        f"👤 {data.get('full_name')}\n"
        f"📞 {data.get('phone')}\n"
        f"🚶 Самовывоз\n"
    )
    if data.get("comment"):
        text += f"💬 {data['comment']}\n"

    await message.answer(text, reply_markup=confirm_order_keyboard())
    await state.set_state(Checkout.confirm)


@router.callback_query(Checkout.confirm, F.data == "checkout_cancel")
async def checkout_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.answer()
    await callback.message.edit_text("Оформление отменено. Корзина сохранена — можно продолжить позже. /cart")


@router.callback_query(Checkout.confirm, F.data == "checkout_confirm")
async def checkout_confirm(callback: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    data = await state.get_data()
    telegram_id = callback.from_user.id
    lines = await get_cart(session, telegram_id)
    if not lines:
        await callback.answer("Корзина пуста.", show_alert=True)
        await state.clear()
        return

    order = await create_order(
        session,
        telegram_id=telegram_id,
        username=callback.from_user.username,
        full_name=data.get("full_name", callback.from_user.full_name),
        phone=data.get("phone", ""),
        comment=data.get("comment"),
        lines=lines,
    )
    await state.clear()
    await callback.answer("Заказ оформлен! 🎉")
    await callback.message.edit_text(
        f"Готово! Ваш заказ #{order.id} принят в обработку.\n\n{format_order_for_user(order)}\n\n"
        "Мы напишем, когда заказ будет готов к самовывозу."
    )

    # Уведомляем админ-чат. Если это по какой-то причине не получится
    # (бот не добавлен в чат, чат удалён и т.п.) — заказ всё равно сохранён в БД,
    # его можно будет увидеть через /orders, поэтому просто логируем проблему.
    try:
        admin_message = await callback.bot.send_message(
            config.admin_chat_id,
            format_order_for_admin(order),
            reply_markup=order_status_keyboard(order.id, order.status),
        )
        await set_order_admin_message(session, order.id, admin_message.chat.id, admin_message.message_id)
    except Exception:
        logger.exception("Не удалось отправить заказ #%s в админ-чат", order.id)


@router.message(F.text == "/myorders")
async def cmd_my_orders(message: Message, session: AsyncSession) -> None:
    orders = await get_user_orders(session, message.from_user.id)
    if not orders:
        await message.answer("У вас пока нет заказов. Загляните в /menu 🥐")
        return
    parts = [format_order_for_user(order) for order in orders]
    await message.answer("\n\n———\n\n".join(parts))
