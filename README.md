# Бот-напоминалка — Telegram Reminder Bot

**Русский** · [English](README.en.md)

Telegram-бот для создания и управления напоминаниями. Напоминания с повторами, откладыванием, приоритетами и тегами. Всё управление — через кнопки.

## Стек
- Python 3.12
- aiogram 3.x
- SQLite + SQLAlchemy (async)
- APScheduler
- Docker + docker compose

## Возможности
- Создание напоминаний естественным языком: «завтра 10:00 позвонить маме», «через 2 часа проверить духовку», «15.11 14:30 встреча»
- Повторяющиеся: ежедневно, еженедельно, ежемесячно
- «Повторять до выполнения» — повтор через 10 минут, пока не нажмёшь ✅
- Откладывание: +15 мин, +1 час
- Приоритеты: 🔴 срочно, 🟡 важно, 🟢 обычное
- Теги: #работа, #личное
- Часовые пояса (настраивается через кнопки)
- Список активных с кнопками редактирования/удаления
- Подтверждение перед удалением
- Статистика и экспорт в JSON
- Защита от спама (throttling)
- Автоочистка выполненных напоминаний старше 30 дней
- Graceful shutdown, retry при ошибках отправки, healthcheck

## Требования
- Python 3.11+
- Telegram Bot Token (от @BotFather)
- Docker (опционально)

## Настройка .env
Скопируйте `.env.example` в `.env` и заполните:
- `BOT_TOKEN` — токен бота
- `ADMIN_ID` — Telegram ID администратора
- `TIMEZONE` — часовой пояс (по умолчанию `Europe/Moscow`)
- `DATABASE_URL` — строка подключения (по умолчанию SQLite)

## Локальный запуск
```bash
cp .env.example .env
# отредактируйте .env

python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m bot.main
```

## Запуск через Docker
```bash
cp .env.example .env
# отредактируйте .env
docker compose up -d --build
```

## Обновление
```bash
git pull
docker compose up -d --build
```

## Лицензия
MIT
