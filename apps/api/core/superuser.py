"""The super user from the settings: admin in every shop and on the platform admin API."""

from __future__ import annotations

import hmac
from uuid import UUID

from fastapi import HTTPException
from passlib.context import CryptContext

from core.config import Settings

SUPERUSER_ROLE = "superuser"
SUPERUSER_FULL_NAME = "Platform Super User"

_pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")


def is_superuser_login(username: str, password: str, settings: Settings) -> bool:
    name_ok = hmac.compare_digest(
        username.strip().lower().encode(), settings.superuser_username.strip().lower().encode()
    )
    # Always run the hash check so a wrong username takes as long as a wrong password.
    try:
        password_ok = _pwd.verify(password, settings.superuser_password_hash)
    except ValueError:
        password_ok = False
    return bool(settings.superuser_username.strip()) and name_ok and password_ok


def is_reserved_username(username: str, settings: Settings) -> bool:
    """The super user's name, in any letter case."""
    return username.strip().lower() == settings.superuser_username.strip().lower()


def reject_reserved_username(username: str, settings: Settings) -> None:
    """Refuse to create a normal user with the super user's name."""
    if is_reserved_username(username, settings):
        raise HTTPException(status_code=400, detail="This username is reserved")


async def ensure_superuser_staff(conn, tenant_id: UUID, settings: Settings) -> UUID:
    """Create or repair the super user's admin staff row in this shop and return its id.

    A row of an owner of before (another name) is switched off.
    """
    return await conn.fetchval(
        """
        WITH owner AS (
            INSERT INTO tenant_data.staff
                (tenant_id, username, password_hash, full_name, role, is_active, is_platform_owner)
            VALUES ($1, $2, $3, $4, 'admin', true, true)
            ON CONFLICT (tenant_id, username) DO UPDATE
            SET password_hash = EXCLUDED.password_hash,
                role = 'admin',
                is_active = true,
                is_platform_owner = true,
                updated_at = now()
            RETURNING id
        ), former AS (
            UPDATE tenant_data.staff SET is_active = false, updated_at = now()
            WHERE tenant_id = $1 AND is_platform_owner AND is_active AND id <> (SELECT id FROM owner)
        )
        SELECT id FROM owner
        """,
        tenant_id,
        settings.superuser_username.strip().lower(),
        settings.superuser_password_hash,
        SUPERUSER_FULL_NAME,
    )
