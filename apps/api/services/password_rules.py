"""Which new passwords are refused. Passwords already set keep working."""

from __future__ import annotations

from pathlib import Path

from fastapi import HTTPException

# The web shows its own translation for exactly this text.
WEAK_PASSWORD = "This password is too easy to guess. Choose another one."

COMMON = frozenset(
    Path(__file__).with_name("common_passwords.txt").read_text(encoding="utf-8").split()
)


def refuse_weak_password(password: str, *names: str | None) -> None:
    """422 for a common password, or one equal to a name (user name, shop address)."""
    folded = password.casefold()
    if folded in COMMON or folded in {name.casefold() for name in names if name}:
        raise HTTPException(status_code=422, detail=WEAK_PASSWORD)
