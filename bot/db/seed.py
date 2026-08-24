"""Загрузка меню из data/menu_seed.json в БД (upsert по code)."""
from __future__ import annotations

import json
import logging
import os

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.db.models import Category, MenuItem

logger = logging.getLogger(__name__)

MENU_SEED_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "data", "menu_seed.json")


async def reload_menu_from_file(session: AsyncSession, path: str = MENU_SEED_PATH) -> tuple[int, int]:
    """Читает JSON с меню и обновляет/добавляет категории и позиции.

    Ничего не удаляет автоматически — если позицию убрали из файла, лучше
    вручную выключить её через админ-команды, чтобы не потерять историю заказов.
    Возвращает (кол-во категорий, кол-во позиций), затронутых обновлением.
    """
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    categories_touched = 0
    items_touched = 0

    for cat_data in data.get("categories", []):
        result = await session.execute(select(Category).where(Category.code == cat_data["code"]))
        category = result.scalar_one_or_none()
        if category is None:
            category = Category(code=cat_data["code"], name=cat_data["name"], sort_order=cat_data.get("sort_order", 0))
            session.add(category)
            await session.flush()
        else:
            category.name = cat_data["name"]
            category.sort_order = cat_data.get("sort_order", 0)
        categories_touched += 1

        for item_data in cat_data.get("items", []):
            result = await session.execute(select(MenuItem).where(MenuItem.code == item_data["code"]))
            item = result.scalar_one_or_none()
            if item is None:
                item = MenuItem(
                    code=item_data["code"],
                    category_id=category.id,
                    name=item_data["name"],
                    description=item_data.get("description", ""),
                    price=item_data["price"],
                    sort_order=item_data.get("sort_order", 0),
                )
                session.add(item)
            else:
                item.category_id = category.id
                item.name = item_data["name"]
                item.description = item_data.get("description", "")
                item.price = item_data["price"]
                item.sort_order = item_data.get("sort_order", 0)
            items_touched += 1

    await session.commit()
    logger.info("Меню обновлено из %s: %d категорий, %d позиций", path, categories_touched, items_touched)
    return categories_touched, items_touched
