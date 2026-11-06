"""Парсинг времени из текста."""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

import dateparser

TZ = None  # set by caller


from zoneinfo import ZoneInfo

def parse_time(text: str, tz=None) -> datetime | None:
    """Парсит время из текста. Возвращает datetime или None."""
    text = text.strip()
    if not text:
        return None

    if isinstance(tz, str):
        try:
            tzinfo = ZoneInfo(tz)
        except Exception:
            tzinfo = None
        tzname = tz
    else:
        tzinfo = tz
        tzname = getattr(tz, "key", None) or "UTC"

    now = datetime.now(tzinfo) if tzinfo else datetime.now()
    now = now.replace(tzinfo=None)

    # "через X минут/часов/дней"
    m = re.match(r"через\s+(\d+)\s*(мин|минут|час|часа|часов|дн|дня|дней|нед|неделю|недели)", text, re.IGNORECASE)
    if m:
        n = int(m.group(1))
        unit = m.group(2).lower()
        if unit.startswith("мин"):
            delta = timedelta(minutes=n)
        elif unit.startswith("час"):
            delta = timedelta(hours=n)
        elif unit.startswith("дн") or unit.startswith("дня") or unit.startswith("дней"):
            delta = timedelta(days=n)
        elif unit.startswith("нед"):
            delta = timedelta(weeks=n)
        else:
            return None
        return now + delta

    # "DD.MM HH:MM" or "DD.MM.YYYY HH:MM"
    m = re.match(r"(\d{1,2})\.(\d{1,2})(?:\.(\d{4}))?\s+(\d{1,2}):(\d{2})", text)
    if m:
        day = int(m.group(1))
        month = int(m.group(2))
        year = int(m.group(3)) if m.group(3) else now.year
        hour = int(m.group(4))
        minute = int(m.group(5))
        try:
            dt = datetime(year, month, day, hour, minute)
            if dt < now and not m.group(3):
                dt = dt.replace(year=year + 1)
            return dt
        except ValueError:
            pass
    dt = dateparser.parse(
        text,
        languages=["ru"],
        settings={
            "PREFER_DATES_FROM": "future",
            "RETURN_AS_TIMEZONE_AWARE": False,
            "TIMEZONE": tzname,
        },
    )
    if dt is None:
        return None

    # Если время не указано — ставим 9:00
    if dt.hour == 0 and dt.minute == 0 and dt.second == 0 and "час" not in text.lower() and ":" not in text:
        dt = dt.replace(hour=9, minute=0, second=0, microsecond=0)

    return dt
