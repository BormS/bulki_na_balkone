from aiogram.fsm.state import State, StatesGroup


class Checkout(StatesGroup):
    """Оформление заказа. Доставки нет — только самовывоз, поэтому шагов немного."""

    waiting_name = State()
    waiting_phone = State()
    waiting_comment = State()
    confirm = State()
