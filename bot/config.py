"""Конфигурация бота-напоминалки."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0") or 0)
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///data/remind.db")
TIMEZONE = os.getenv("TIMEZONE", "Europe/Moscow")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

DATA_DIR = Path("data")
DATA_DIR.mkdir(parents=True, exist_ok=True)
