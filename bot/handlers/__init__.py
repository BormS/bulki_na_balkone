"""Сборка всех роутеров бота."""
from __future__ import annotations

from aiogram import Dispatcher

from bot.handlers.admin import menu_admin as admin_menu_router
from bot.handlers.admin import orders as admin_orders_router
from bot.handlers.user import cart as user_cart_router
from bot.handlers.user import checkout as user_checkout_router
from bot.handlers.user import menu as user_menu_router
from bot.handlers.user import start as user_start_router


def register_all_routers(dp: Dispatcher) -> None:
    # Порядок важен: более специфичные (админские) роутеры регистрируем первыми,
    # чтобы, например, команды в админ-чате не перехватывались общими хендлерами.
    dp.include_router(admin_orders_router.router)
    dp.include_router(admin_menu_router.router)
    dp.include_router(user_start_router.router)
    dp.include_router(user_menu_router.router)
    dp.include_router(user_cart_router.router)
    dp.include_router(user_checkout_router.router)
