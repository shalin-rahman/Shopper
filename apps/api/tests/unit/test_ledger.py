"""The posting service: only whole, balanced journals on accounts that exist."""

from __future__ import annotations

import re
from pathlib import Path
from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from uuid import UUID

import pytest

from services.ledger import LedgerError, money_account, post, post_money, post_sale
from tests.unit.ledger_fake import LedgerFake

CTX = SimpleNamespace(tenant_id=UUID(int=9))
REF, STAFF, A, B = (UUID(int=n) for n in (1, 2, 11, 12))
DAY = date(2026, 12, 24)
D = Decimal


async def _post(conn, *lines, **extra):
    return await post(conn, CTX, ref_type="test", ref_id=REF, entry_date=DAY, lines=list(lines), **extra)


@pytest.mark.parametrize("method, code", [
    ("cash", "1000"), ("other", "1000"), ("bank", "1001"), ("check", "1001"), ("bkash", "1002"),
    ("nagad", "1002"), ("rocket", "1002"), ("card", "1003"), ("sslcommerz", "1003"),
])
def test_money_account(method, code):
    assert money_account(method) == code


async def test_a_journal_has_one_id_and_drops_zero_lines():
    conn = LedgerFake()

    journal = await _post(
        conn, ("1000", D("10"), D(0), "in"), ("2200", D(0), D(0), "no VAT"), ("4000", D(0), D("10"), "sale"),
        branch_id=A, created_by=STAFF)

    [row] = conn.journals
    assert row["journal_id"] == journal and journal is not None
    assert (row["tenant_id"], row["entry_date"], row["ref_type"], row["ref_id"], row["created_by"]) == (
        CTX.tenant_id, DAY, "test", REF, STAFF)
    assert conn.lines() == [("1000", 10, 0, A), ("4000", 0, 10, A)]


async def test_nothing_is_written_when_every_line_is_zero():
    conn = LedgerFake()
    assert await _post(conn, ("1000", D(0), D(0), "x")) is None
    assert conn.journals == []


@pytest.mark.parametrize("lines", [
    [("1000", D("10"), D(0), "x"), ("4000", D(0), D("9.99"), "x")],
    [("1000", D("10"), D("10"), "both sides")],
    [("1000", D("-10"), D(0), "x"), ("4000", D(0), D("-10"), "x")],
    [("1000", D("10"), D(0), "x"), ("9999", D(0), D("10"), "no such account")],
])
async def test_a_wrong_journal_is_refused(lines):
    conn = LedgerFake()
    with pytest.raises(LedgerError):
        await _post(conn, *lines)
    assert conn.journals == []


async def test_money_taken_at_another_branch_leaves_each_branch_balanced():
    conn = LedgerFake()

    await post_money(conn, CTX, ref_type="payment", ref_id=REF, method="cash", amount=D("500"),
                     entry_date=DAY, against="1100", branch_id=A, money_branch_id=B)

    assert conn.lines() == [("1000", 500, 0, B), ("1100", 0, 500, A), ("1900", 0, 500, B), ("1900", 500, 0, A)]


async def test_a_refund_is_the_payment_turned_round():
    conn = LedgerFake()
    await post_money(conn, CTX, ref_type="refund", ref_id=REF, method="bkash", amount=D("5"),
                     entry_date=DAY, against="1100", branch_id=A, refund=True)
    assert conn.lines() == [("1002", 0, 5, A), ("1100", 5, 0, A)]


async def test_income_below_zero_goes_to_the_debit_side():
    """A sale given away whole, whose total the till rounded down: VAT 7.50, total 7.49."""
    conn = LedgerFake()
    await post_sale(conn, CTX, ref_type="sale", ref_id=REF, total=D("7.49"), vat=D("7.50"), entry_date=DAY,
                    movements="sale", text="S1", branch_id=A)
    assert conn.lines() == [("1100", D("7.49"), 0, A), ("2200", 0, D("7.50"), A), ("4000", D("0.01"), 0, A)]


async def test_amounts_are_rounded_as_the_columns_are():
    """Rounding total, VAT and the rest on their own would leave 0.0001 between the sides."""
    conn = LedgerFake()
    await post_sale(conn, CTX, ref_type="sale", ref_id=REF, total=D("10.00005"), vat=D("0.00005"), entry_date=DAY,
                    movements="sale", text="S1", branch_id=A)
    assert conn.lines() == [("1100", D("10.0001"), 0, A), ("2200", 0, D("0.0001"), A), ("4000", 0, D("10"), A)]


def test_only_the_ledger_service_writes_ledger_entries():
    api = Path(__file__).resolve().parents[2]
    writes = re.compile(r"(INSERT\s+INTO|UPDATE|DELETE\s+FROM)\s+tenant_data\.ledger_entries", re.IGNORECASE)
    writers = {
        path.relative_to(api).as_posix()
        for path in api.rglob("*.py")
        if "tests" not in path.relative_to(api).parts and writes.search(path.read_text(encoding="utf-8"))
    }
    assert writers == {"services/ledger.py"}
