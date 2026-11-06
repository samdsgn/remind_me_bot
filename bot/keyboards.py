"""Inline-клавиатуры для напоминаний."""
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def confirm_kb(repeat: str | None = None, until_done: bool = False) -> InlineKeyboardMarkup:
    rows = []
    repeat_row = [
        InlineKeyboardButton(text=("✅ Ежедневно" if repeat == "daily" else "Ежедневно"), callback_data="rem:repeat:daily"),
        InlineKeyboardButton(text=("✅ Еженедельно" if repeat == "weekly" else "Еженедельно"), callback_data="rem:repeat:weekly"),
        InlineKeyboardButton(text=("✅ Ежемесячно" if repeat == "monthly" else "Ежемесячно"), callback_data="rem:repeat:monthly"),
    ]
    rows.append(repeat_row)
    rows.append([InlineKeyboardButton(text=("✅ Повторять до выполнения" if until_done else "Повторять до выполнения"), callback_data="rem:until_done:toggle")])
    rows.append([
        InlineKeyboardButton(text="✅ Создать", callback_data="rem:confirm:create"),
        InlineKeyboardButton(text="✖ Отменить", callback_data="rem:confirm:cancel"),
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def reminder_action_kb(reminder_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="⏰ +15 мин", callback_data=f"rem:snooze:15:{reminder_id}"),
            InlineKeyboardButton(text="⏰ +1 час", callback_data=f"rem:snooze:60:{reminder_id}"),
        ],
        [InlineKeyboardButton(text="✅ Выполнено", callback_data=f"rem:done:{reminder_id}")],
    ])
