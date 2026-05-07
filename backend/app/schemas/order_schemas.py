from __future__ import annotations
"""Order API schemas (request/response)."""

from pydantic import BaseModel, Field
from app.models.order import OrderStatus, OrderType


class OrderItemModifierRequest(BaseModel):
    name: str
    price_adjustment: float = 0.0


class OrderItemRequest(BaseModel):
    menu_item_id: str
    quantity: int = Field(ge=1, le=50)
    modifiers: list[OrderItemModifierRequest] = []
    special_instructions: str = ""


class CreateOrderRequest(BaseModel):
    restaurant_id: str
    table_id: str
    items: list[OrderItemRequest] = Field(min_length=1)
    order_type: OrderType = OrderType.DINE_IN
    customer_name: str = ""
    session_id: str = ""
    notes: str = ""
    is_vip: bool = False


class UpdateOrderStatusRequest(BaseModel):
    status: OrderStatus


class OrderItemResponse(BaseModel):
    menu_item_id: str
    name: str
    quantity: int
    unit_price: float
    modifiers: list[OrderItemModifierRequest] = []
    special_instructions: str = ""
    total_price: float


class OrderResponse(BaseModel):
    order_id: str
    restaurant_id: str
    table_id: str
    items: list[OrderItemResponse]
    status: OrderStatus
    order_type: OrderType
    customer_name: str
    session_id: str
    notes: str
    total_amount: float
    priority: int
    is_vip: bool
    created_at: str
    updated_at: str


class OrderListResponse(BaseModel):
    orders: list[OrderResponse]
    count: int
