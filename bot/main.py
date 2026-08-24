"""Точка входа: запуск бота на long polling с автоматическим перезапуском
при обрыве соединения, инициализация БД и начального меню."""
from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from bot.config import config
from bot.db.base import SessionLocal, close_db, init_db
from bot.db.seed import reload_menu_from_file
from bot.handlers import register_all_routers
from bot.middlewares.db_session import DbSessionMiddleware
from bot.middlewares.error_handling import register_error_handler

logger = logging.getLogger(__name__)

RESTART_DELAY_SECONDS = 5


def setup_logging() -> None:
    logging.basicConfig(
        level=config.log_level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    )
    logging.getLogger("aiogram.event").setLevel(logging.WARNING)


async def seed_menu_if_empty() -> None:
    """При первом запуске (пустая таблица категорий) сразу подгружаем стартовое меню
    из data/menu_seed.json, чтобы бот не был пустым сразу после деплоя."""
    from sqlalchemy import select

    from bot.db.models import Category

    async with SessionLocal() as session:
        result = await session.execute(select(Category.id).limit(1))
        if result.scalar_one_or_none() is None:
            try:
                await reload_menu_from_file(session)
                logger.info("Стартовое меню загружено из data/menu_seed.json")
            except FileNotFoundError:
                logger.warning("data/menu_seed.json не найден — меню пустое, добавьте позиции вручную")


async def run() -> None:
    setup_logging()
    logger.info("Инициализация базы данных...")
    await init_db()
    await seed_menu_if_empty()

    bot = Bot(token=config.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=MemoryStorage())

    dp.update.middleware(DbSessionMiddleware())
    register_error_handler(dp, bot)
    register_all_routers(dp)

    await bot.delete_webhook(drop_pending_updates=False)

    # Если polling упадёт из-за временной сетевой проблемы или ошибки Telegram API,
    # не роняем процесс целиком, а пробуем переподключиться через паузу. Плюс к этому
    # Docker перезапустит контейнер, если процесс всё же завершится (см. docker-compose.yml).
    try:
        while True:
            try:
                logger.info("Бот запущен, начинаю polling...")
                await dp.start_polling(bot)
                break  # dp.stop_polling() был вызван осознанно — выходим
            except (KeyboardInterrupt, asyncio.CancelledError):
                raise
            except Exception:
                logger.exception(
                    "Polling упал с ошибкой, перезапуск через %s секунд", RESTART_DELAY_SECONDS
                )
                await asyncio.sleep(RESTART_DELAY_SECONDS)
    finally:
        await bot.session.close()
        await close_db()
        logger.info("Бот остановлен.")


def main() -> None:
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
