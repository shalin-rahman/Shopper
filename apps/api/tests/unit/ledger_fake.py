"""In-memory stand-in for the SQL in services.ledger.

Router fakes call `ledger.handles(sql)` first and pass the call on when it is true.
"""

from __future__ import annotations

from decimal import Decimal

from services.ledger import SYSTEM_CODES


class LedgerFake:
    def __init__(self, codes=SYSTEM_CODES, cost="0"):
        self.codes = set(codes)
        self.cost = Decimal(cost)
        # One entry per post: the values of the insert, by name.
        self.journals = []

    @staticmethod
    def handles(sql: str) -> bool:
        return any(part in sql for part in (
            "FROM tenant_data.accounts", "FROM tenant_data.bank_accounts", "INSERT INTO tenant_data.ledger_entries", "AS movement_cost"))

    async def fetchval(self, sql, *args):
        # No bank accounts are set up, so money goes by its method.
        return None if "bank_accounts" in sql else self.cost

    async def fetch(self, sql, *args):
        return [{"code": code} for code in args[1] if code in self.codes]

    async def execute(self, sql, *args):
        names = ("tenant_id", "journal_id", "entry_date", "ref_type", "ref_id", "created_by",
                 "codes", "debits", "credits", "descriptions", "branches")
        self.journals.append(dict(zip(names, args, strict=True)))

    def lines(self, index=-1) -> list[tuple]:
        """(account, debit, credit, branch) of one journal."""
        j = self.journals[index]
        return list(zip(j["codes"], j["debits"], j["credits"], j["branches"], strict=True))
