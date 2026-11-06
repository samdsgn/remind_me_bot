"""FSM состояния для создания напоминания."""
from aiogram.fsm.state import State, StatesGroup


class CreateReminder(StatesGroup):
    awaiting_text = State()
    confirm = State()
    editing = State()
