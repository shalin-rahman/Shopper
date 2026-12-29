"""Shops' payment gateway secrets, saved as "enc1:" and Fernet text under SECRETS_KEY (D36).

A value without the prefix was saved before this and is read as it is, until scripts/encrypt_secrets.py runs.
"""

from __future__ import annotations

from cryptography.fernet import Fernet, InvalidToken

PREFIX = "enc1:"
SECRET_COLUMNS = ("sslcommerz_store_password", "bkash_app_secret", "bkash_password", "nagad_private_key")


class SecretUnreadable(Exception):
    """SECRETS_KEY is missing, is not a key, or is not the one the value was saved with."""


def _fernet(key: str | None) -> Fernet:
    try:
        return Fernet((key or "").strip().encode())
    except ValueError:
        # The message never quotes the key.
        raise SecretUnreadable("SECRETS_KEY is missing or is not a key") from None


def seal(value: str, key: str | None) -> str:
    return PREFIX + _fernet(key).encrypt(value.encode()).decode()


def reveal(value: str, key: str | None) -> str:
    if not value.startswith(PREFIX):
        return value
    try:
        return _fernet(key).decrypt(value[len(PREFIX):].encode()).decode()
    except InvalidToken:
        raise SecretUnreadable("The value was saved with another SECRETS_KEY") from None
