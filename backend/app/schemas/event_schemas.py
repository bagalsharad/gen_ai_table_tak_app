from __future__ import annotations
"""Event schemas for the event-driven architecture."""

from enum import Enum
from pydantic import BaseModel
from app.utils.id_generator import generate_id, utc_now


class EventType(str, Enum):
    ORDER_CREATED = "OrderCreated"
    ORDER_CONFIRMED = "OrderConfirmed"
    ORDER_PREPARING = "OrderPreparing"
    ORDER_READY = "OrderReady"
    ORDER_SERVED = "OrderServed"
    ORDER_CANCELLED = "OrderCancelled"
    POS_SYNC_REQUESTED = "POSSyncRequested"
    POS_SYNC_COMPLETED = "POSSyncCompleted"
    POS_SYNC_FAILED = "POSSyncFailed"
    KITCHEN_OVERLOADED = "KitchenOverloaded"
    TABLE_SESSION_STARTED = "TableSessionStarted"
    TABLE_SESSION_ENDED = "TableSessionEnded"


class DomainEvent(BaseModel):
    event_id: str = ""
    event_type: EventType
    source: str = "tabletak-backend"
    correlation_id: str = ""
    restaurant_id: str
    timestamp: str = ""
    payload: dict = {}

    def model_post_init(self, __context) -> None:
        if not self.event_id:
            self.event_id = generate_id("EVT-")
        if not self.timestamp:
            self.timestamp = utc_now()
        if not self.correlation_id:
            self.correlation_id = generate_id("COR-")
