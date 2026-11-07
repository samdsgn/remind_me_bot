"""Обработчики команд."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta

from aiogram import Router, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, ReplyKeyboardMarkup, KeyboardButton

from bot.database import async_session
from bot.keyboards import confirm_kb, reminder_action_kb
from bot.models import Reminder, ReminderStatus, UserSettings
from bot.parser import parse_time
from bot.states import CreateReminder

logger = logging.getLogger("remind")
router = Router()


MAIN_KB = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="➕ Напоминание"), KeyboardButton(text="📋 Список")],
        [KeyboardButton(text="📊 Статистика"), KeyboardButton(text="📤 Экспорт")],
        [KeyboardButton(text="🗑 Удалить"), KeyboardButton(text="⚙️ Часовой пояс")],
    ],
    resize_keyboard=True,
)


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer("👋 Привет! Я бот-напоминалка.\nИспользуй кнопки ниже.", reply_markup=MAIN_KB)


@router.message(F.text == "➕ Напоминание")
async def btn_remind(message: Message) -> None:
    await message.answer(
        "Введите напоминание в формате:\n"
        "&lt;время&gt; &lt;текст&gt;\n\n"
        "Примеры:\n"
        "завтра 10:00 позвонить маме\n"
        "через 2 часа проверить духовку\n"
        "15.11 14:30 встреча с клиентом"
    )


@router.message(F.text == "📊 Статистика")
async def btn_stats(message: Message) -> None:
    await cmd_stats(message)


@router.message(F.text == "📤 Экспорт")
async def btn_export(message: Message) -> None:
    await cmd_export(message)


@router.message(F.text == "📋 Список")
async def btn_list(message: Message) -> None:
    await cmd_list(message)


@router.message(F.text == "🗑 Удалить")
async def btn_delete(message: Message) -> None:
    await cmd_list(message)


@router.message(F.text == "⚙️ Часовой пояс")
async def btn_tz(message: Message) -> None:
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
    zones = ["Europe/Moscow", "Europe/Kiev", "Asia/Almaty", "Europe/Berlin", "UTC"]
    rows = [[InlineKeyboardButton(text=z, callback_data=f"tz:{z}")] for z in zones]
    await message.answer("Выберите часовой пояс:", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))


@router.message(Command("stats"))
async def cmd_stats(message: Message) -> None:
    async with async_session() as session:
        from sqlalchemy import select, func
        stmt = select(Reminder.status, func.count()).where(Reminder.user_id == message.from_user.id).group_by(Reminder.status)
        result = await session.execute(stmt)
        rows = result.all()
    lines = ["📊 Статистика:"]
    for status, cnt in rows:
        lines.append(f"{status}: {cnt}")
    await message.answer("\n".join(lines))


@router.message(Command("export"))
async def cmd_export(message: Message) -> None:
    async with async_session() as session:
        from sqlalchemy import select
        stmt = select(Reminder).where(Reminder.user_id == message.from_user.id)
        result = await session.execute(stmt)
        reminders = result.scalars().all()
    import json
    data = [
        {
            "id": r.id,
            "text": r.text,
            "fire_at": r.fire_at.isoformat(),
            "status": r.status,
            "repeat": r.repeat,
            "priority": r.priority,
            "tags": r.tags,
        }
        for r in reminders
    ]
    path = "/tmp/reminders_export.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    from aiogram.types import FSInputFile
    await message.answer_document(FSInputFile(path), caption="Экспорт напоминаний")
async def cmd_start(message: Message) -> None:
    await message.answer(
        "⏰ Бот-напоминалка\n\n"
        "Создать напоминание:\n"
        "/remind &lt;время&gt; &lt;текст&gt;\n\n"
        "Примеры:\n"
        "/remind завтра 10:00 позвонить маме\n"
        "/remind через 2 часа проверить духовку\n"
        "/remind 15.11 14:30 встреча с клиентом\n\n"
        "Команды:\n"
        "/list — список активных напоминаний\n"
        "/delete &lt;id&gt; — удалить напоминание\n"
        "/tz &lt;зона&gt; — часовой пояс (напр. Europe/Moscow)",
        reply_markup=MAIN_KB,
    )


async def get_user_tz(user_id: int) -> str:
    async with async_session() as session:
        from sqlalchemy import select
        stmt = select(UserSettings).where(UserSettings.user_id == user_id)
        result = await session.execute(stmt)
        us = result.scalar_one_or_none()
        return us.timezone if us else "Europe/Moscow"


@router.message(Command("tz"))
async def cmd_tz(message: Message) -> None:
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        tz = await get_user_tz(message.from_user.id)
        await message.answer(f"Текущий часовой пояс: {tz}\nИспользование: /tz Europe/Moscow")
        return
    tz = args[1].strip()
    async with async_session() as session:
        from sqlalchemy import select
        stmt = select(UserSettings).where(UserSettings.user_id == message.from_user.id)
        result = await session.execute(stmt)
        us = result.scalar_one_or_none()
        if us is None:
            us = UserSettings(user_id=message.from_user.id, timezone=tz)
            session.add(us)
        else:
            us.timezone = tz
        await session.commit()
    await message.answer(f"✅ Часовой пояс установлен: {tz}")


@router.message(Command("remind"))
async def cmd_remind(message: Message, state: FSMContext) -> None:
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer(
            "Использование: /remind &lt;время&gt; &lt;текст&gt;\n\n"
            "Примеры:\n"
            "/remind завтра 10:00 позвонить маме\n"
            "/remind через 2 часа проверить духовку\n"
            "/remind 15.11 14:30 встреча с клиентом"
        )
        return

    rest = args[1].strip()
    if not rest:
        await message.answer("Укажите время и текст напоминания.")
        return

    tz = await get_user_tz(message.from_user.id)
    fire_at = None
    text = None
    repeat = None
    for n_words in (3, 2, 1):
        parts = rest.split(maxsplit=n_words)
        if len(parts) < n_words + 1:
            continue
        time_candidate = " ".join(parts[:n_words])
        text_candidate = " ".join(parts[n_words:])
        if not text_candidate:
            continue
        # detect recurring keywords
        low = time_candidate.lower()
        if "кажд" in low:
            if "день" in low or "дня" in low or "дней" in low:
                repeat = "daily"
            elif "недел" in low:
                repeat = "weekly"
            elif "месяц" in low:
                repeat = "monthly"
            # remove the recurring word from time candidate for parsing
            time_candidate = time_candidate.replace("каждый", "").replace("каждую", "").replace("каждое", "").replace("каждые", "").strip()
        fire_at = parse_time(time_candidate, tz=tz)
        if fire_at:
            text = text_candidate
            break

    if fire_at is None or text is None:
        await message.answer(
            "Не удалось распознать время. Попробуйте другой формат.\n\n"
            "Примеры:\n"
            "/remind завтра 10:00 позвонить маме\n"
            "/remind через 2 часа проверить духовку\n"
            "/remind 15.11 14:30 встреча с клиентом"
        )
        return

    if fire_at <= datetime.now():
        await message.answer("Время должно быть в будущем.")
        return

    await state.set_state(CreateReminder.confirm)
    await state.update_data(fire_at=fire_at.isoformat(), text=text, repeat=repeat, until_done=False)

    await message.answer(
        f"Создать напоминание?\n\n"
        f"⏰ {fire_at.strftime('%d.%m.%Y %H:%M')}\n"
        f"📝 {text}\n\n"
        "Выберите повтор и нажмите «Создать» или «Отменить».",
        reply_markup=confirm_kb(repeat=repeat),
    )


@router.callback_query(CreateReminder.confirm, F.data.startswith("rem:repeat:"))
async def cb_repeat(cb: CallbackQuery, state: FSMContext) -> None:
    repeat = cb.data.split(":")[2]
    data = await state.get_data()
    current = data.get("repeat")
    new_repeat = None if current == repeat else repeat
    await state.update_data(repeat=new_repeat)
    data = await state.get_data()
    await cb.message.edit_text(
        f"Создать напоминание?\n\n"
        f"⏰ {datetime.fromisoformat(data['fire_at']).strftime('%d.%m.%Y %H:%M')}\n"
        f"📝 {data['text']}\n\n"
        "Выберите повтор и нажмите «Создать» или «Отменить».",
        reply_markup=confirm_kb(repeat=new_repeat, until_done=data.get("until_done", False)),
    )
    await cb.answer()


@router.callback_query(CreateReminder.confirm, F.data == "rem:until_done:toggle")
async def cb_until_done(cb: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    new_val = not data.get("until_done", False)
    await state.update_data(until_done=new_val)
    data = await state.get_data()
    await cb.message.edit_text(
        f"Создать напоминание?\n\n"
        f"⏰ {datetime.fromisoformat(data['fire_at']).strftime('%d.%m.%Y %H:%M')}\n"
        f"📝 {data['text']}\n\n"
        "Выберите повтор и нажмите «Создать» или «Отменить».",
        reply_markup=confirm_kb(repeat=data.get("repeat"), until_done=new_val),
    )
    await cb.answer()


@router.callback_query(CreateReminder.confirm, F.data == "rem:confirm:create")
async def cb_create(cb: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    fire_at = datetime.fromisoformat(data["fire_at"])
    text = data["text"]
    repeat = data.get("repeat")
    until_done = data.get("until_done", False)

    import re as _re
    tags = " ".join(_re.findall(r"#\w+", text)) or None
    priority = "normal"
    if "🔴" in text:
        priority = "high"
    elif "🟡" in text:
        priority = "medium"

    async with async_session() as session:
        reminder = Reminder(
            user_id=cb.from_user.id,
            text=text,
            fire_at=fire_at,
            status="active",
            repeat=repeat,
            repeat_until_done=until_done,
            priority=priority,
            tags=tags,
        )
        session.add(reminder)
        await session.commit()
        await session.refresh(reminder)
        rid = reminder.id

    await state.clear()
    await cb.message.edit_text(
        f"✅ Напоминание создано!\n\n"
        f"⏰ {fire_at.strftime('%d.%m.%Y %H:%M')}\n"
        f"📝 {text}",
    )
    await cb.answer()


@router.callback_query(CreateReminder.confirm, F.data == "rem:confirm:cancel")
async def cb_cancel(cb: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await cb.message.edit_text("✖ Создание отменено.")
    await cb.answer()


@router.message(Command("list"))
async def cmd_list(message: Message) -> None:
    async with async_session() as session:
        from sqlalchemy import select
        stmt = select(Reminder).where(
            Reminder.user_id == message.from_user.id,
            Reminder.status == "active",
        ).order_by(Reminder.fire_at)
        result = await session.execute(stmt)
        reminders = result.scalars().all()

    if not reminders:
        await message.answer("Нет активных напоминаний.")
        return

    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
    lines = ["📋 Активные напоминания:\n"]
    rows = []
    for r in reminders:
        repeat_info = f" [{r.repeat}]" if r.repeat else ""
        prio = {"high": "🔴", "medium": "🟡", "normal": "🟢"}.get(r.priority, "")
        label = f"{prio} {r.fire_at.strftime('%d.%m %H:%M')} — {r.text}{repeat_info}"
        lines.append(label)
        rows.append([InlineKeyboardButton(text=label, callback_data=f"rem:view:{r.id}")])
    await message.answer("\n".join(lines), reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))


@router.callback_query(F.data.startswith("rem:delask:"))
async def cb_delask(cb: CallbackQuery) -> None:
    rid = int(cb.data.split(":")[2])
    async with async_session() as session:
        from sqlalchemy import select
        stmt = select(Reminder).where(Reminder.id == rid, Reminder.user_id == cb.from_user.id)
        result = await session.execute(stmt)
        rem = result.scalar_one_or_none()
        if rem is None:
            await cb.answer("Не найдено", show_alert=True)
            return
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Да, удалить", callback_data=f"rem:del:{rid}"),
         InlineKeyboardButton(text="❌ Отмена", callback_data=f"rem:delcancel:{rid}")],
    ])
    await cb.message.answer(f"Удалить напоминание «{rem.text}»?", reply_markup=kb)
    await cb.answer()


@router.callback_query(F.data.startswith("rem:delcancel:"))
async def cb_delcancel(cb: CallbackQuery) -> None:
    await cb.message.edit_text("Отменено.")
    await cb.answer()


@router.callback_query(F.data.startswith("rem:del:"))
async def cb_del(cb: CallbackQuery) -> None:
    rid = int(cb.data.split(":")[2])
    async with async_session() as session:
        from sqlalchemy import select
        stmt = select(Reminder).where(Reminder.id == rid, Reminder.user_id == cb.from_user.id)
        result = await session.execute(stmt)
        reminder = result.scalar_one_or_none()
        if not reminder:
            await cb.answer("Не найдено", show_alert=True)
            return
        info = f"{reminder.fire_at.strftime('%d.%m %H:%M')} — {reminder.text}"
        reminder.status = "cancelled"
        await session.commit()
    await cb.message.edit_text(f"✅ Напоминание {info} удалено.\n\nСоздать новое? Нажмите ➕ Напоминание.")
    await cb.answer()


@router.message(Command("delete"))
async def cmd_delete(message: Message) -> None:
    args = message.text.split()
    if len(args) < 2:
        await message.answer("Использование: /delete &lt;id&gt;")
        return
    try:
        rid = int(args[1])
    except ValueError:
        await message.answer("ID должен быть числом.")
        return

    async with async_session() as session:
        from sqlalchemy import select
        stmt = select(Reminder).where(Reminder.id == rid, Reminder.user_id == message.from_user.id)
        result = await session.execute(stmt)
        reminder = result.scalar_one_or_none()
        if not reminder:
            await message.answer("Напоминание не найдено.")
            return
        reminder.status = "cancelled"
        await session.commit()

    await message.answer(f"✅ Напоминание #{rid} удалено.")


@router.callback_query(F.data.startswith("rem:snooze:"))
async def cb_snooze(cb: CallbackQuery) -> None:
    parts = cb.data.split(":")
    minutes = int(parts[2])
    rid = int(parts[3])
    async with async_session() as session:
        from sqlalchemy import select
        stmt = select(Reminder).where(Reminder.id == rid, Reminder.user_id == cb.from_user.id)
        result = await session.execute(stmt)
        reminder = result.scalar_one_or_none()
        if reminder is None:
            await cb.answer("Не найдено", show_alert=True)
            return
        reminder.fire_at = datetime.now() + timedelta(minutes=minutes)
        reminder.status = "active"
        reminder.fired_at = None
        await session.commit()
    await cb.message.edit_text(f"⏰ Отложено на {minutes} мин.")
    await cb.answer()


@router.callback_query(F.data.startswith("tz:"))
async def cb_tz(cb: CallbackQuery) -> None:
    tz = cb.data.split(":", 1)[1]
    async with async_session() as session:
        from sqlalchemy import select
        stmt = select(UserSettings).where(UserSettings.user_id == cb.from_user.id)
        result = await session.execute(stmt)
        us = result.scalar_one_or_none()
        if us is None:
            us = UserSettings(user_id=cb.from_user.id, timezone=tz)
            session.add(us)
        else:
            us.timezone = tz
        await session.commit()
    await cb.message.edit_text(f"✅ Часовой пояс: {tz}")
    await cb.answer()


@router.callback_query(F.data.startswith("rem:view:"))
async def cb_view(cb: CallbackQuery) -> None:
    rid = int(cb.data.split(":")[2])
    async with async_session() as session:
        from sqlalchemy import select
        stmt = select(Reminder).where(Reminder.id == rid, Reminder.user_id == cb.from_user.id)
        result = await session.execute(stmt)
        rem = result.scalar_one_or_none()
        if rem is None:
            await cb.answer("Не найдено", show_alert=True)
            return
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✏️ Изменить", callback_data=f"rem:edit:{rid}"),
         InlineKeyboardButton(text="🗑 Удалить", callback_data=f"rem:delask:{rid}")],
    ])
    await cb.message.answer(f"⏰ {rem.fire_at.strftime('%d.%m.%Y %H:%M')}\n📝 {rem.text}", reply_markup=kb)
    await cb.answer()


@router.callback_query(F.data.startswith("rem:edit:"))
async def cb_edit(cb: CallbackQuery, state: FSMContext) -> None:
    rid = int(cb.data.split(":")[2])
    await state.set_state(CreateReminder.editing)
    await state.update_data(reminder_id=rid)
    await cb.message.answer("Введите новое напоминание в формате: &lt;время&gt; &lt;текст&gt;")
    await cb.answer()


@router.message(CreateReminder.editing)
async def process_edit(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    rid = data["reminder_id"]
    rest = message.text.strip()
    # parse time+text
    tz = await get_user_tz(message.from_user.id)
    fire_at = None
    text = None
    for n_words in (3, 2, 1):
        parts = rest.split(maxsplit=n_words)
        if len(parts) < n_words + 1:
            continue
        tc = " ".join(parts[:n_words])
        txt = " ".join(parts[n_words:])
        if not txt:
            continue
        fire_at = parse_time(tc, tz=tz)
        if fire_at:
            text = txt
            break
    if fire_at is None or text is None:
        await message.answer("Не распознано время. Попробуйте ещё раз.")
        return
    async with async_session() as session:
        from sqlalchemy import select
        stmt = select(Reminder).where(Reminder.id == rid, Reminder.user_id == message.from_user.id)
        result = await session.execute(stmt)
        rem = result.scalar_one_or_none()
        if rem is None:
            await message.answer("Не найдено.")
            await state.clear()
            return
        rem.text = text
        rem.fire_at = fire_at
        await session.commit()
    await state.clear()
    await message.answer(f"✅ Обновлено: {fire_at.strftime('%d.%m %H:%M')} — {text}")


@router.message(F.text, ~F.text.startswith("/"))
async def generic_text(message: Message, state: FSMContext) -> None:
    # Ignore button labels (handled above)
    if message.text in ("➕ Напоминание", "📋 Список", "📊 Статистика", "📤 Экспорт", "🗑 Удалить", "⚙️ Часовой пояс"):
        return
    # Treat any plain text as a reminder specification: "<time> <text>"
    rest = message.text.strip()
    if not rest:
        return

    tz = await get_user_tz(message.from_user.id)
    fire_at = None
    text = None
    repeat = None
    for n_words in (3, 2, 1):
        parts = rest.split(maxsplit=n_words)
        if len(parts) < n_words + 1:
            continue
        time_candidate = " ".join(parts[:n_words])
        text_candidate = " ".join(parts[n_words:])
        if not text_candidate:
            continue
        low = time_candidate.lower()
        if "кажд" in low:
            if "день" in low or "дня" in low or "дней" in low:
                repeat = "daily"
            elif "недел" in low:
                repeat = "weekly"
            elif "месяц" in low:
                repeat = "monthly"
            time_candidate = time_candidate.replace("каждый", "").replace("каждую", "").replace("каждое", "").replace("каждые", "").strip()
        fire_at = parse_time(time_candidate, tz=tz)
        if fire_at:
            text = text_candidate
            break

    if fire_at is None or text is None:
        await message.answer(
            "Не распознано время. Пример: завтра 10:00 позвонить маме"
        )
        return

    if fire_at <= datetime.now():
        await message.answer("Время должно быть в будущем.")
        return

    await state.set_state(CreateReminder.confirm)
    await state.update_data(fire_at=fire_at.isoformat(), text=text, repeat=repeat, until_done=False)

    await message.answer(
        f"Создать напоминание?\n\n"
        f"⏰ {fire_at.strftime('%d.%m.%Y %H:%M')}\n"
        f"📝 {text}\n\n"
        "Выберите повтор и нажмите «Создать» или «Отменить».",
        reply_markup=confirm_kb(repeat=repeat),
    )

@router.callback_query(F.data.startswith("rem:done:"))
async def cb_done(cb: CallbackQuery) -> None:
    rid = int(cb.data.split(":")[2])
    async with async_session() as session:
        from sqlalchemy import select
        stmt = select(Reminder).where(Reminder.id == rid, Reminder.user_id == cb.from_user.id)
        result = await session.execute(stmt)
        reminder = result.scalar_one_or_none()
        if reminder is None:
            await cb.answer("Не найдено", show_alert=True)
            return
        reminder.status = "done"
        await session.commit()
    await cb.message.edit_text("✅ Выполнено.")
    await cb.answer()
