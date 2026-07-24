from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class HostCreate(BaseModel):
    hostname: str = Field(
        min_length=1, max_length=255, pattern=r"^[a-zA-Z0-9]([a-zA-Z0-9.-]*[a-zA-Z0-9])?$"
    )
    ip: str | None = Field(
        default=None,
        max_length=45,
        pattern=r"^[0-9a-fA-F.:]+$",
        description="Optional IP to ping directly, skipping DNS resolution of hostname",
    )


class HostRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    hostname: str
    ip: str | None
    is_active: bool
    created_at: datetime


class LatencyRecordRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    latency_ms: float | None
    status: str
    timestamp: datetime


class StatsRead(BaseModel):
    host_id: int
    period: str
    count: int
    avg_ms: float | None
    min_ms: float | None
    max_ms: float | None
    p95_ms: float | None
