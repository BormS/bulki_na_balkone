"""Глобальный обработчик ошибок: логирует и уведомляет админ-чат, не роняя бота."""
from __future__ import annotations

import logging
import time

from aiogram import Bot, Dispatcher
from aiogram.types import ErrorEvent

from bot.config import config

logger = logging.getLogger(__name__)

# Простая защита от спама одинаковыми ошибками в админ-чат (не чаще раза в минуту).
_last_notified_at: float = 0.0
_NOTIFY_COOLDOWN_SECONDS = 60.0


def register_error_handler(dp: Dispatcher, bot: Bot) -> None:
    @dp.errors()
    async def handle_error(event: ErrorEvent) -> bool:
        global _last_notified_at

        logger.exception(
            "Необработанная ошибка при обработке апдейта %s",
            event.update.update_id if event.update else "?",
            exc_info=event.exception,
        )

        now = time.monotonic()
        if now - _last_notified_at > _NOTIFY_COOLDOWN_SECONDS:
            _last_notified_at = now
            try:
                await bot.send_message(
                    config.admin_chat_id,
                    f"⚠️ В боте произошла ошибка: {type(event.exception).__name__}: {event.exception}\n"
                    "Подробности — в логах сервера.",
                )
            except Exception:
                # Если даже уведомление об ошибке не отправилось (например, бот не в чате
                # или нет сети) — просто логируем, но не роняем обработчик ошибок.
                logger.exception("Не удалось отправить уведомление об ошибке в админ-чат")

        # Пытаемся вежливо ответить пользователю, если это апдейт с сообщением.
        try:
            update = event.update
            if update.message is not None:
                await update.message.answer("Что-то пошло не так 😔 Попробуйте, пожалуйста, ещё раз чуть позже.")
            elif update.callback_query is not None:
                await update.callback_query.answer("Ошибка, попробуйте ещё раз", show_alert=True)
        except Exception:
            logger.exception("Не удалось отправить пользователю сообщение об ошибке")

        return True
