"""Модели базы данных."""
from __future__ import annotations

from datetime import datetime
from enum import Enum

from sqlalchemy import BigInteger, DateTime, Integer, String, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class ReminderStatus(str, Enum):
    active = "active"
    done = "done"
    cancelled = "cancelled"


class UserSettings(Base):
    __tablename__ = "user_settings"
    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    timezone: Mapped[str] = mapped_column(String(50), default="Europe/Moscow", nullable=False)


class Reminder(Base):
    __tablename__ = "reminders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    fire_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(20), default=ReminderStatus.active.value, nullable=False)
    repeat: Mapped[str | None] = mapped_column(String(20), nullable=True)  # daily, weekly, monthly, None
    repeat_until_done: Mapped[bool] = mapped_column(default=False, nullable=False)
    repeat_interval: Mapped[int] = mapped_column(Integer, default=15, nullable=False)  # minutes
    priority: Mapped[str] = mapped_column(String(10), default="normal", nullable=False)  # high/medium/normal
    tags: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), nullable=False)
    fired_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
