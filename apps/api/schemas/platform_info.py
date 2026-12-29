from __future__ import annotations

from pydantic import BaseModel


class PlatformInfoOut(BaseModel):
    """Who runs this server, for the legal pages. Anyone can read it: add nothing private. Empty means not given."""

    brand: str
    name: str
    address: str
    email: str
    phone: str
    support_hours_en: str
    support_hours_bn: str
