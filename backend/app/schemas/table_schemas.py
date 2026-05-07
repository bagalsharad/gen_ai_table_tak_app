from __future__ import annotations
"""Table API schemas."""

from pydantic import BaseModel, Field
from app.models.table import TableStatus


class StartSessionRequest(BaseModel):
    customer_count: int = Field(ge=1, le=20, default=1)


class TableResponse(BaseModel):
    table_id: str
    restaurant_id: str
    table_number: int
    capacity: int
    status: TableStatus
    session_id: str | None = None
    zone: str


class TableSessionResponse(BaseModel):
    session_id: str
    restaurant_id: str
    table_id: str
    customer_count: int
    started_at: str
    ended_at: str | None = None
    is_active: bool


class TableListResponse(BaseModel):
    tables: list[TableResponse]
    count: int
