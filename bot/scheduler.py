"""Планировщик напоминаний."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from bot.config import TIMEZONE
from bot.database import async_session
from bot.keyboards import reminder_action_kb
from bot.models import Reminder, ReminderStatus

logger = logging.getLogger("remind")

scheduler = AsyncIOScheduler(timezone=TIMEZONE)


async def check_reminders(bot) -> None:
    """Проверяет и отправляет сработавшие напоминания."""
    now = datetime.now(ZoneInfo(TIMEZONE)).replace(tzinfo=None)
    async with async_session() as session:
        from sqlalchemy import select
        stmt = select(Reminder).where(
            Reminder.status == ReminderStatus.active.value,
            Reminder.fire_at <= now,
        )
        result = await session.execute(stmt)
        reminders = result.scalars().all()

        for r in reminders:
            try:
                await bot.send_message(
                    chat_id=r.user_id,
                    text=f"⏰ Напоминание:\n\n{r.text}",
                    reply_markup=reminder_action_kb(r.id),
                )
                r.fired_at = now

                if r.repeat == "daily":
                    r.fire_at = r.fire_at + timedelta(days=1)
                    r.status = ReminderStatus.active.value
                    r.fired_at = None
                elif r.repeat == "weekly":
                    r.fire_at = r.fire_at + timedelta(weeks=1)
                    r.status = ReminderStatus.active.value
                    r.fired_at = None
                elif r.repeat == "monthly":
                    r.fire_at = r.fire_at + timedelta(days=30)
                    r.status = ReminderStatus.active.value
                    r.fired_at = None
                elif r.repeat_until_done:
                    r.fire_at = now + timedelta(minutes=r.repeat_interval)
                    r.fired_at = None
                    r.status = ReminderStatus.active.value
                else:
                    r.status = ReminderStatus.done.value

                await session.commit()
                logger.info("Sent reminder %s to %s", r.id, r.user_id)
            except Exception as e:
                logger.exception("Failed to send reminder %s: %s", r.id, e)
                r.retry_count += 1
                if r.retry_count >= 3:
                    r.status = ReminderStatus.cancelled.value
                await session.commit()


def start_scheduler(bot) -> None:
    scheduler.add_job(
        check_reminders,
        trigger=IntervalTrigger(seconds=30),
        args=[bot],
        id="reminder_check",
        replace_existing=True,
    )
    scheduler.add_job(
        cleanup_old,
        trigger="cron",
        hour=3,
        minute=0,
        id="cleanup_old",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("Планировщик запущен")


async def cleanup_old() -> None:
    """Удаляет выполненные напоминания старше 30 дней."""
    from datetime import timedelta
    cutoff = datetime.now(ZoneInfo(TIMEZONE)).replace(tzinfo=None) - timedelta(days=30)
    async with async_session() as session:
        from sqlalchemy import delete
        await session.execute(
            delete(Reminder).where(
                Reminder.status == ReminderStatus.done.value,
                Reminder.fired_at < cutoff,
            )
        )
        await session.commit()
    logger.info("Cleaned up old done reminders")


def stop_scheduler() -> None:
    scheduler.shutdown(wait=True)
    logger.info("Планировщик остановлен")
