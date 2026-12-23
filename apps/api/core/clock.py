"""Business time. Shops work on Bangladesh dates, whatever clock the server runs on."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

# Bangladesh is UTC+6 all year, so no time zone database is needed.
SHOP_TZ = timezone(timedelta(hours=6), "Asia/Dhaka")


def shop_now() -> datetime:
    return datetime.now(SHOP_TZ)


def shop_today() -> date:
    return shop_now().date()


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
