# Telegram Reminder Bot

[Русский](README.md) · **English**

A Telegram bot to create and manage reminders: repeating, snoozing, with priorities and tags. Everything is driven by buttons.

## Stack
- Python 3.12
- aiogram 3.x
- SQLite + SQLAlchemy (async)
- APScheduler
- Docker + docker compose

## Features
- Natural-language reminders: "tomorrow 10:00 call mom", "in 2 hours check the oven", "15.11 14:30 meeting"
- Repeating: daily, weekly, monthly
- "Repeat until done" — nags every 10 minutes until you press ✅
- Snooze: +15 min, +1 hour
- Priorities: 🔴 urgent, 🟡 important, 🟢 normal
- Tags: #work, #personal
- Time zones, configurable with buttons
- Active reminder list with edit/delete buttons
- Confirmation before deletion
- Stats and JSON export
- Anti-spam throttling
- Auto-cleanup of completed reminders older than 30 days
- Graceful shutdown, retry on send errors, healthcheck

## Requirements
- Python 3.11+
- Telegram Bot Token (from @BotFather)
- Docker (optional)

## .env setup
Copy `.env.example` to `.env` and fill in:
- `BOT_TOKEN` — bot token
- `ADMIN_ID` — admin Telegram ID
- `TIMEZONE` — time zone (default `Europe/Moscow`)
- `DATABASE_URL` — connection string (SQLite by default)

## Running locally
```bash
cp .env.example .env
# edit .env

python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m bot.main
```

## Running with Docker
```bash
cp .env.example .env
# edit .env
docker compose up -d --build
```

## Updating
```bash
git pull
docker compose up -d --build
```

## License
MIT
