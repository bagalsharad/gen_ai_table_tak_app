from __future__ import annotations
"""Order domain models."""

from enum import Enum
from dataclasses import dataclass, field
from app.utils.id_generator import generate_order_id, utc_now


class OrderStatus(str, Enum):
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    PREPARING = "PREPARING"
    READY = "READY"
    SERVED = "SERVED"
    CANCELLED = "CANCELLED"


class OrderType(str, Enum):
    DINE_IN = "DINE_IN"
    TAKEOUT = "TAKEOUT"
    DELIVERY = "DELIVERY"


@dataclass
class OrderItemModifier:
    name: str
    price_adjustment: float = 0.0


@dataclass
class OrderItem:
    menu_item_id: str
    name: str
    quantity: int
    unit_price: float
    modifiers: list[OrderItemModifier] = field(default_factory=list)
    special_instructions: str = ""

    @property
    def total_price(self) -> float:
        modifier_total = sum(m.price_adjustment for m in self.modifiers)
        return (self.unit_price + modifier_total) * self.quantity


@dataclass
class Order:
    restaurant_id: str
    table_id: str
    items: list[OrderItem]
    order_id: str = field(default_factory=generate_order_id)
    status: OrderStatus = OrderStatus.PENDING
    order_type: OrderType = OrderType.DINE_IN
    customer_name: str = ""
    session_id: str = ""
    notes: str = ""
    created_at: str = field(default_factory=utc_now)
    updated_at: str = field(default_factory=utc_now)
    priority: int = 0
    is_vip: bool = False

    @property
    def total_amount(self) -> float:
        return sum(item.total_price for item in self.items)
