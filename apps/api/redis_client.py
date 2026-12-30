"""Optional Redis (async). Only the health check uses it today."""

from __future__ import annotations

import logging
from typing import Any

log = logging.getLogger(__name__)


async def connect_redis(url: str | None) -> Any:
    if not (url or "").strip():
        log.info("Redis disabled (empty redis_url)")
        return None
    try:
        import redis.asyncio as redis

        client = redis.from_url(
            url.strip(),
            decode_responses=True,
            socket_connect_timeout=2.0,
            socket_timeout=5.0,
        )
        await client.ping()
        log.info("Redis connected")
        return client
    except Exception as e:
        log.warning("Redis unavailable (%s); continuing without Redis", e)
        return None


async def close_redis(client: Any) -> None:
    if client is None:
        return
    try:
        await client.aclose()
    except Exception as e:
        log.warning("Redis close: %s", e)
