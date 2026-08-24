from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards.user import categories_keyboard
from bot.services.menu_service import get_categories

router = Router(name="user_start")

WELCOME_TEXT = (
    "Привет! 🥐 Это бот «Булки на балконе».\n\n"
    "Здесь можно посмотреть меню и оформить заказ на самовывоз.\n"
    "Выбери категорию, чтобы посмотреть, что есть сегодня:"
)


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, session: AsyncSession) -> None:
    await state.clear()
    categories = await get_categories(session)
    await message.answer(WELCOME_TEXT, reply_markup=categories_keyboard(categories))


@router.message(Command("menu"))
async def cmd_menu(message: Message, state: FSMContext, session: AsyncSession) -> None:
    await state.clear()
    categories = await get_categories(session)
    await message.answer("Меню:", reply_markup=categories_keyboard(categories))


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(
        "/menu — посмотреть меню\n"
        "/cart — открыть корзину\n"
        "/myorders — мои последние заказы\n"
        "/help — эта подсказка"
    )
