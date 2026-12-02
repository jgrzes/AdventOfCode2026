"""Event calendar: how many days a year has and when each one unlocks.

Puzzles unlock at midnight US Eastern time, which is 06:00 in Poland.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

EASTERN = ZoneInfo("America/New_York")
FIRST_YEAR = 2015

#: Advent of Code ran for 25 days up to and including 2024, and 12 days since 2025.
LONG_EVENT_DAYS = 25
SHORT_EVENT_DAYS = 12
SHORT_EVENT_FROM = 2025


def now_eastern() -> datetime:
    return datetime.now(tz=EASTERN)


def current_year() -> int:
    return now_eastern().year


def max_day(year: int) -> int:
    return SHORT_EVENT_DAYS if year >= SHORT_EVENT_FROM else LONG_EVENT_DAYS


def valid_years() -> range:
    return range(FIRST_YEAR, current_year() + 1)


def unlock_time(year: int, day: int) -> datetime:
    """Midnight Eastern on December `day`."""
    return datetime(year, 12, day, 0, 0, 0, tzinfo=EASTERN)


def is_unlocked(year: int, day: int, now: datetime | None = None) -> bool:
    if not 1 <= day <= max_day(year):
        return False
    return (now or now_eastern()) >= unlock_time(year, day)


def last_unlocked(year: int, now: datetime | None = None) -> int:
    """Highest day number currently available, or 0 if the event has not started."""
    now = now or now_eastern()
    limit = max_day(year)
    if year < now.year:
        return limit
    if year > now.year or now.month != 12:
        return 0
    return min(now.day, limit)


def unlocked_days(year: int, now: datetime | None = None) -> list[int]:
    return list(range(1, last_unlocked(year, now) + 1))


def today_day(year: int, now: datetime | None = None) -> int | None:
    """Today's puzzle number, or None when nothing is unlocking today."""
    now = now or now_eastern()
    if year != now.year or now.month != 12 or now.day > max_day(year):
        return None
    return now.day


def time_until_unlock(year: int, day: int, now: datetime | None = None) -> timedelta:
    """How long until the puzzle unlocks. Zero or negative once it is out."""
    return unlock_time(year, day) - (now or now_eastern())


def format_countdown(delta: timedelta) -> str:
    total = int(delta.total_seconds())
    if total <= 0:
        return "00:00:00"
    days, rest = divmod(total, 86400)
    hours, rest = divmod(rest, 3600)
    minutes, seconds = divmod(rest, 60)
    if days:
        return f"{days}d {hours:02d}:{minutes:02d}:{seconds:02d}"
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
