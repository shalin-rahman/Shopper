"""Central configuration from environment / .env — use get_settings() instead of os.getenv in app code."""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_DEV_JWT_SECRET = "shopper-dev-secret-change-in-prod"
MIN_JWT_SECRET_LENGTH = 32
DEFAULT_SUPERUSER_USERNAME = "shalin"
DEFAULT_SUPERUSER_PASSWORD_HASH = "$2b$12$5vcS4ARXV3abCXknIbXLMeyTz05dfW8pjL/4w8azJx6/W61R8qnBi"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    testing: bool = False
    tenant_isolation_mode: str = "rls"  # rls or schema
    integration_test: bool = False
    database_url: str = "postgresql://shopper_app:shopper_app_change_me@localhost:5432/shopper"
    migrate_database_url: str | None = None
    platform_root_domain: str | None = None
    # Dev only: honour X-Shopper-Tenant and map localhost hosts to a tenant.
    allow_tenant_override: bool = False
    storefront_public_base_url: str | None = None
    # Days a printed invoice's QR pay link stays valid. Screen links stay at 24h.
    printed_checkout_link_days: int = Field(default=30, ge=1, le=365)
    jwt_secret_key: str = DEFAULT_DEV_JWT_SECRET
    jwt_algorithm: str = "HS256"
    cors_allow_origins: str = "*"
    shopper_admin_api_key: str | None = None
    # Built in so the account exists on every deploy, even after a database wipe.
    superuser_username: str = DEFAULT_SUPERUSER_USERNAME
    superuser_password_hash: str = DEFAULT_SUPERUSER_PASSWORD_HASH
    redis_url: str | None = "redis://redis:6379/0"
    redis_ipn_ttl_seconds: int = 86_400  # IPN replay suppression key TTL (seconds); <= 0 falls back to 86400
    sslcommerz_store_id: str | None = None
    sslcommerz_store_password: str | None = None

    @field_validator(
        "migrate_database_url",
        "storefront_public_base_url",
        "shopper_admin_api_key",
        "redis_url",
        mode="before",
    )
    @classmethod
    def empty_str_to_none(cls, v: object) -> object:
        if v == "":
            return None
        return v

    @field_validator("superuser_username", "superuser_password_hash", mode="before")
    @classmethod
    def blank_superuser_uses_default(cls, v: object, info) -> object:
        if isinstance(v, str) and not v.strip():
            return cls.model_fields[info.field_name].default
        return v

    def assert_safe_for_runtime(self) -> None:
        """Refuse to serve real traffic with a JWT secret anyone can read in the repo."""
        if self.testing:
            return
        secret = self.jwt_secret_key.strip()
        if not secret or secret == DEFAULT_DEV_JWT_SECRET:
            raise RuntimeError("Set JWT_SECRET_KEY to a long random value before starting the API")
        if len(secret) < MIN_JWT_SECRET_LENGTH:
            raise RuntimeError(f"JWT_SECRET_KEY must be at least {MIN_JWT_SECRET_LENGTH} characters")

    def cors_origins_list(self) -> list[str]:
        raw = self.cors_allow_origins.strip()
        if raw == "*":
            return ["*"]
        return [o.strip() for o in raw.split(",") if o.strip()]

    def normalize_dsn(self, dsn: str) -> str:
        if "+asyncpg" in dsn:
            return dsn.replace("postgresql+asyncpg://", "postgresql://", 1)
        return dsn


@lru_cache
def get_settings() -> Settings:
    return Settings()


def clear_settings_cache() -> None:
    get_settings.cache_clear()
