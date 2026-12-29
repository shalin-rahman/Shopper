from __future__ import annotations

from fastapi import APIRouter, Request

from core.config import get_settings
from schemas.platform_info import PlatformInfoOut

router = APIRouter(prefix="/v1/platform-info", tags=["platform"])


@router.get("", response_model=PlatformInfoOut)
async def platform_info(request: Request) -> PlatformInfoOut:
    """The operator's details from the OPERATOR_* settings, without signing in."""
    settings = getattr(request.app.state, "settings", None) or get_settings()
    return PlatformInfoOut(
        **{field: getattr(settings, f"operator_{field}") for field in PlatformInfoOut.model_fields}
    )
