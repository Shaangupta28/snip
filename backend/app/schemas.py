"""The shapes of requests and responses. FastAPI turns these into the /docs page."""
from datetime import datetime

from pydantic import BaseModel, Field


class UsernameIn(BaseModel):
    username: str = Field(pattern=r"^[a-zA-Z0-9_.-]{3,30}$")


class CeremonyIn(BaseModel):
    flow_id: str
    credential: dict  # what the browser's passkey API returned


class LinkCreate(BaseModel):
    url: str
    alias: str | None = None
    expires_in_days: int | None = Field(default=None, ge=1, le=365)


class LinkUpdate(BaseModel):
    url: str


class LinkOut(BaseModel):
    id: int
    code: str
    short_url: str
    target_url: str
    created_at: datetime
    expires_at: datetime | None
    clicks: int


class LinkList(BaseModel):
    items: list[LinkOut]
    total: int


class DayCount(BaseModel):
    date: str
    clicks: int


class NameCount(BaseModel):
    name: str
    clicks: int


class Stats(BaseModel):
    total_clicks: int
    period_clicks: int
    daily: list[DayCount]
    referrers: list[NameCount]
    devices: list[NameCount]


class Summary(BaseModel):
    links: int
    clicks_total: int
    clicks_7d: int
