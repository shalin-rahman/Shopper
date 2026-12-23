"""Business dates are Bangladesh dates, and a late sale keeps the day it was made."""

from datetime import date, datetime, timedelta, timezone

from core import clock
from routers.pos import OfflinePunchOrder, _clash_number

NOW = datetime(2026, 12, 23, 12, 0, tzinfo=clock.SHOP_TZ)


def _order(**extra):
    return OfflinePunchOrder.model_validate(
        {"id": "1_1", "orderNumber": "ORD-1", "total": "1.00", "subtotal": "1.00", **extra}
    )


def test_sale_time_without_a_value_is_now(monkeypatch):
    monkeypatch.setattr(clock, "shop_now", lambda: NOW)
    assert clock.sale_time(None) == NOW


def test_sale_time_without_an_offset_is_bangladesh_time(monkeypatch):
    monkeypatch.setattr(clock, "shop_now", lambda: NOW)
    assert clock.sale_time(datetime(2026, 11, 5, 23, 30)) == datetime(2026, 11, 5, 17, 30, tzinfo=timezone.utc)


def test_sale_time_in_the_future_is_now(monkeypatch):
    monkeypatch.setattr(clock, "shop_now", lambda: NOW)
    assert clock.sale_time(NOW + timedelta(days=1)) == NOW


def test_sale_date_follows_bangladesh_midnight(monkeypatch):
    monkeypatch.setattr(clock, "shop_now", lambda: NOW)
    assert clock.sale_time(datetime(2026, 11, 5, 17, 30, tzinfo=timezone.utc)).date() == date(2026, 11, 5)
    assert clock.sale_time(datetime(2026, 11, 5, 18, 30, tzinfo=timezone.utc)).date() == date(2026, 11, 6)


def test_order_reads_both_spellings_of_created_at():
    assert _order(createdAt="2026-11-05T10:00:00").created_at == datetime(2026, 11, 5, 10)
    assert _order(created_at="2026-11-05T10:00:00").created_at == datetime(2026, 11, 5, 10)
    assert _order().created_at is None


def test_clash_number_is_stable_and_differs_per_order():
    first = _clash_number("ORD-1", "a")
    assert first == _clash_number("ORD-1", "a")
    assert first != _clash_number("ORD-1", "b")
    assert first.startswith("ORD-1-") and len(first) == len("ORD-1-") + 6
