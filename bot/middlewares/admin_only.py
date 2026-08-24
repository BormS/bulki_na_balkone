"""Фильтр: разрешает хендлер только для доверенных админ-пользователей (личка с ботом)."""
from __future__ import annotations

from aiogram.filters import Filter
from aiogram.types import Message

from bot.config import config


class IsAdminUser(Filter):
    async def __call__(self, message: Message) -> bool:
        return message.from_user is not None and message.from_user.id in config.admin_user_ids
