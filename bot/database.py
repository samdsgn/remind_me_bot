"""Движок и сессия БД."""
from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from bot.config import DATABASE_URL

engine = create_async_engine(DATABASE_URL, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def init_db() -> None:
    from bot.models import Base
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    # Lightweight migration for new columns
    async with engine.begin() as conn:
        for col, ddl in [
            ("repeat_until_done", "ALTER TABLE reminders ADD COLUMN repeat_until_done BOOLEAN DEFAULT 0 NOT NULL"),
            ("repeat_interval", "ALTER TABLE reminders ADD COLUMN repeat_interval INTEGER DEFAULT 15 NOT NULL"),
            ("priority", "ALTER TABLE reminders ADD COLUMN priority VARCHAR(10) DEFAULT 'normal' NOT NULL"),
            ("tags", "ALTER TABLE reminders ADD COLUMN tags VARCHAR(200)"),
        ]:
            try:
                await conn.execute(__import__("sqlalchemy").text(ddl))
            except Exception:
                pass
