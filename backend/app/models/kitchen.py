from __future__ import annotations
"""Kitchen domain models."""

from enum import Enum
from dataclasses import dataclass, field
from app.utils.id_generator import utc_now


class KitchenItemStatus(str, Enum):
    QUEUED = "QUEUED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"


@dataclass
class KitchenQueueItem:
    restaurant_id: str
    order_id: str
    order_item_index: int
    item_name: str
    quantity: int
    priority: int = 0
    estimated_prep_time: int = 10
    assigned_station: str = "general"
    status: KitchenItemStatus = KitchenItemStatus.QUEUED
    queued_at: str = field(default_factory=utc_now)
    started_at: str | None = None
    completed_at: str | None = None
    special_instructions: str = ""
