"""Загрузка и валидация конфигурации из переменных окружения / .env."""
from __future__ import annotations

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


def _parse_admin_ids(raw: str | None) -> set[int]:
    if not raw:
        return set()
    result: set[int] = set()
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        try:
            result.add(int(part))
        except ValueError:
            continue
    return result


@dataclass(frozen=True)
class Config:
    bot_token: str
    admin_chat_id: int
    admin_user_ids: set[int] = field(default_factory=set)
    database_url: str = "sqlite+aiosqlite:///./data/bot.db"
    log_level: str = "INFO"

    @classmethod
    def load(cls) -> "Config":
        token = os.getenv("BOT_TOKEN", "").strip()
        if not token:
            raise RuntimeError(
                "BOT_TOKEN не задан. Получи токен у @BotFather и добавь его в .env "
                "(см. .env.example)."
            )

        admin_chat_raw = os.getenv("ADMIN_CHAT_ID", "").strip()
        if not admin_chat_raw:
            raise RuntimeError(
                "ADMIN_CHAT_ID не задан. Это ID группы/чата, куда будут приходить заказы "
                "(см. .env.example для инструкции, как его узнать)."
            )
        try:
            admin_chat_id = int(admin_chat_raw)
        except ValueError as exc:
            raise RuntimeError("ADMIN_CHAT_ID должен быть целым числом.") from exc

        return cls(
            bot_token=token,
            admin_chat_id=admin_chat_id,
            admin_user_ids=_parse_admin_ids(os.getenv("ADMIN_USER_IDS")),
            database_url=os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./data/bot.db").strip(),
            log_level=os.getenv("LOG_LEVEL", "INFO").strip().upper(),
        )


config = Config.load()
