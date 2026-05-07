from __future__ import annotations
"""Table domain models."""

from enum import Enum
from dataclasses import dataclass, field
from app.utils.id_generator import utc_now


class TableStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    OCCUPIED = "OCCUPIED"
    RESERVED = "RESERVED"
    CLEANING = "CLEANING"


@dataclass
class Table:
    restaurant_id: str
    table_id: str
    table_number: int
    capacity: int
    status: TableStatus = TableStatus.AVAILABLE
    session_id: str | None = None
    zone: str = "main"


@dataclass
class TableSession:
    session_id: str
    restaurant_id: str
    table_id: str
    customer_count: int = 1
    started_at: str = field(default_factory=utc_now)
    ended_at: str | None = None
    is_active: bool = True
