"""Central configuration from environment / .env — use get_settings() instead of os.getenv in app code."""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Literal

import bcrypt
from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_DEV_JWT_SECRET = "shopper-dev-secret-change-in-prod"
MIN_JWT_SECRET_LENGTH = 32
MIN_ADMIN_KEY_LENGTH = 32
# Was the built-in super user password. It stays readable in this public repository's history.
PUBLISHED_SUPERUSER_PASSWORD = "RedNose@2020"
_BCRYPT_HASH = re.compile(r"\$2[aby]\$\d\d\$[./A-Za-z0-9]{53}")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    testing: bool = False
    # Row security is the only isolation there is; any other value stops the start.
    tenant_isolation_mode: Literal["rls"] = "rls"
    integration_test: bool = False
    database_url: str = "postgresql://shopper_app:shopper_app_change_me@localhost:5432/shopper"
    migrate_database_url: str | None = None
    platform_root_domain: str | None = None
    # Dev only: honour X-Shopper-Tenant and map localhost hosts to a tenant.
    allow_tenant_override: bool = False
    storefront_public_base_url: str | None = None
    # Server limits. A change needs a restart.
    staff_session_hours: int = Field(default=12, ge=1, le=24)  # one shop day
    db_pool_size: int = Field(default=10, ge=2, le=50)  # connections of each database pool
    web_concurrency: int = Field(default=1, ge=1, le=16)  # API worker processes
    db_own_pool_limit: int = Field(default=10, ge=1, le=100)  # shops' own database pools, per worker
    db_query_timeout_seconds: int = Field(default=30, ge=5, le=90)  # under the gateway's 100 s
    # How long an unfinished online payment holds its share of an invoice.
    payment_hold_minutes: int = Field(default=30, ge=15, le=120)
    # Days a printed invoice's QR pay link stays valid. Screen links stay at 24h.
    printed_checkout_link_days: int = Field(default=30, ge=1, le=365)
    jwt_secret_key: str = DEFAULT_DEV_JWT_SECRET
    jwt_algorithm: str = "HS256"
    # Other sites that may call the API from a browser. Empty: none with a real domain, all without one.
    cors_allow_origins: str = ""
    shopper_admin_api_key: str | None = None
    # The platform owner, admin in every shop. Kept in the settings, so it outlives a database wipe.
    superuser_username: str = ""
    superuser_password_hash: str = ""
    # Who runs this server, for the public legal pages. The pages leave out what is empty.
    operator_brand: str = ""
    operator_name: str = ""
    operator_address: str = ""
    operator_email: str = ""
    operator_phone: str = ""
    operator_support_hours_en: str = ""
    operator_support_hours_bn: str = ""
    # Days a newly registered shop tries free. Empty: the trial has no end.
    trial_days: int | None = Field(default=None, ge=1, le=3650)
    # New shops one address may make in a day, and the seconds between two tries.
    registration_daily_limit: int = Field(default=3, ge=1)
    registration_min_seconds: int = Field(default=10, ge=0, le=86_400)
    # A new shop waits until the platform admin approves it.
    registration_approval: bool = False
    redis_url: str | None = None
    sslcommerz_store_id: str | None = None
    sslcommerz_store_password: str | None = None
    # Fernet key for the shops' own gateway secrets. Without it they cannot be saved or read.
    secrets_key: str | None = None

    @field_validator(
        "migrate_database_url",
        "storefront_public_base_url",
        "shopper_admin_api_key",
        "redis_url",
        "secrets_key",
        mode="before",
    )
    @classmethod
    def empty_str_to_none(cls, v: object) -> object:
        if v == "":
            return None
        return v

    @field_validator(
        "registration_daily_limit", "registration_min_seconds", "registration_approval",
        "staff_session_hours", "db_pool_size", "web_concurrency", "db_own_pool_limit", "db_query_timeout_seconds", "payment_hold_minutes",
        mode="before",
    )
    @classmethod
    def empty_means_default(cls, v: object, info) -> object:
        # Compose passes an unset variable as an empty string.
        if isinstance(v, str) and not v.strip():
            return cls.model_fields[info.field_name].default
        return v

    @field_validator("trial_days", mode="before")
    @classmethod
    def empty_trial_days(cls, v: object) -> object:
        return None if isinstance(v, str) and not v.strip() else v

    @field_validator(
        "superuser_username", "superuser_password_hash",
        "operator_brand", "operator_name", "operator_address", "operator_email", "operator_phone",
        "operator_support_hours_en", "operator_support_hours_bn",
        mode="before",
    )
    @classmethod
    def strip_text(cls, v: object) -> object:
        return v.strip() if isinstance(v, str) else v

    @model_validator(mode="after")
    def storefront_follows_root_domain(self) -> "Settings":
        root = (self.platform_root_domain or "").strip()
        if root and not (self.storefront_public_base_url or "").strip():
            self.storefront_public_base_url = f"https://{root}"
        return self

    def assert_safe_for_runtime(self) -> None:
        """Refuse to serve real traffic with a secret or a login anyone can read in the repo."""
        real_domain = self._has_real_domain()
        if self.testing:
            # Testing makes every visitor an admin and skips the checks below.
            if real_domain:
                raise RuntimeError("TESTING cannot be used with a real PLATFORM_ROOT_DOMAIN")
            return
        secret = self.jwt_secret_key.strip()
        if not secret or secret == DEFAULT_DEV_JWT_SECRET:
            raise RuntimeError("Set JWT_SECRET_KEY to a long random value before starting the API")
        if len(secret) < MIN_JWT_SECRET_LENGTH:
            raise RuntimeError(f"JWT_SECRET_KEY must be at least {MIN_JWT_SECRET_LENGTH} characters")
        if not self.superuser_username or not self.superuser_password_hash:
            raise RuntimeError("Set SUPERUSER_USERNAME and SUPERUSER_PASSWORD_HASH before starting the API")
        if not _BCRYPT_HASH.fullmatch(self.superuser_password_hash):
            raise RuntimeError(
                "SUPERUSER_PASSWORD_HASH is not a whole bcrypt hash. In a .env file for Docker Compose, "
                "put it in single quotes, or Compose removes the parts after each $"
            )
        if bcrypt.checkpw(PUBLISHED_SUPERUSER_PASSWORD.encode(), self.superuser_password_hash.encode()):
            raise RuntimeError(
                "SUPERUSER_PASSWORD_HASH is for the password published in this repository. Choose another one"
            )
        admin_key = (self.shopper_admin_api_key or "").strip()
        if admin_key and len(admin_key) < MIN_ADMIN_KEY_LENGTH:
            raise RuntimeError(f"SHOPPER_ADMIN_API_KEY must be empty or at least {MIN_ADMIN_KEY_LENGTH} characters")
        if real_domain and self.allow_tenant_override:
            raise RuntimeError("Set ALLOW_TENANT_OVERRIDE=false on a server with a real PLATFORM_ROOT_DOMAIN")
        if real_domain and "*" in self.cors_origins_list():
            raise RuntimeError("CORS_ALLOW_ORIGINS cannot be * with a real PLATFORM_ROOT_DOMAIN. Leave it empty")

    def _has_real_domain(self) -> bool:
        return (self.platform_root_domain or "").strip().lower() not in ("", "localhost")

    def cors_origins_list(self) -> list[str]:
        origins = [o.strip() for o in self.cors_allow_origins.split(",") if o.strip()]
        if "*" in origins or (not origins and not self._has_real_domain()):
            return ["*"]
        return origins

    def normalize_dsn(self, dsn: str) -> str:
        if "+asyncpg" in dsn:
            return dsn.replace("postgresql+asyncpg://", "postgresql://", 1)
        return dsn


@lru_cache
def get_settings() -> Settings:
    return Settings()


def clear_settings_cache() -> None:
    get_settings.cache_clear()
