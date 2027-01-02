"""Business time. Shops work on Bangladesh dates, whatever clock the server runs on."""

from __future__ import annotations

from calendar import monthrange
from datetime import date, datetime, timedelta, timezone

# Bangladesh is UTC+6 all year, so no time zone database is needed.
SHOP_TZ = timezone(timedelta(hours=6), "Asia/Dhaka")


def shop_now() -> datetime:
    return datetime.now(SHOP_TZ)


def shop_today() -> date:
    return shop_now().date()


def fiscal_year(day: date) -> int:
    """The first year of the Bangladeshi fiscal year, which starts on 1 July."""
    return day.year if day.month >= 7 else day.year - 1


def warranty_until(sold_at: datetime, months: int) -> date:
    """The last day of a warranty of this many months, in shop time."""
    sold = sold_at.astimezone(SHOP_TZ).date()
    year, month = divmod(sold.year * 12 + sold.month - 1 + months, 12)
    return sold.replace(year=year, month=month + 1, day=min(sold.day, monthrange(year, month + 1)[1]))


def sale_time(value: datetime | None) -> datetime:
    """When a till sale was made, in shop time.

    Tills send local time with no offset. A time in the future means the
    phone's clock is wrong, so the server's time is used.
    """
    now = shop_now()
    if value is None:
        return now
    made = value.replace(tzinfo=SHOP_TZ) if value.tzinfo is None else value.astimezone(SHOP_TZ)
    return min(made, now)
