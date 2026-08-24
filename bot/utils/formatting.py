"""Форматирование текстов сообщений."""
from __future__ import annotations

from bot.db.models import Order, STATUS_LABELS
from bot.services.cart_service import CartLine


def format_price(value: float) -> str:
    return f"{value:,.0f}".replace(",", " ") + " ₽"


def format_cart(lines: list[CartLine]) -> str:
    if not lines:
        return "Корзина пуста."
    rows = []
    total = 0.0
    for line in lines:
        rows.append(f"• {line.item.name} × {line.quantity} = {format_price(line.subtotal)}")
        total += line.subtotal
    rows.append("")
    rows.append(f"Итого: {format_price(total)}")
    return "\n".join(rows)


def format_order_for_admin(order: Order) -> str:
    rows = [
        f"<b>Заказ #{order.id}</b>",
        f"Статус: {STATUS_LABELS.get(order.status, order.status)}",
        "",
        f"👤 {order.full_name}",
        f"📞 {order.phone}",
        f"🔗 {'@' + order.username if order.username else '(нет username)'}",
        "🚶 Самовывоз",
    ]
    if order.comment:
        rows.append(f"💬 {order.comment}")
    rows.append("")
    for item in order.items:
        rows.append(f"• {item.name_snapshot} × {item.quantity} = {format_price(float(item.price_snapshot) * item.quantity)}")
    rows.append("")
    rows.append(f"<b>Итого: {format_price(float(order.total_amount))}</b>")
    return "\n".join(rows)


def format_order_for_user(order: Order) -> str:
    rows = [
        f"Заказ #{order.id} — {STATUS_LABELS.get(order.status, order.status)}",
        "",
    ]
    for item in order.items:
        rows.append(f"• {item.name_snapshot} × {item.quantity}")
    rows.append("")
    rows.append(f"Итого: {format_price(float(order.total_amount))}")
    return "\n".join(rows)
