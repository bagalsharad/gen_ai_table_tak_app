from __future__ import annotations
"""Order service — business logic for order operations."""

import logging
from app.models.order import Order, OrderItem, OrderItemModifier, OrderStatus
from app.models.kitchen import KitchenQueueItem
from app.repositories.order_repo import OrderRepository
from app.repositories.menu_repo import MenuRepository
from app.repositories.kitchen_repo import KitchenRepository
from app.schemas.order_schemas import CreateOrderRequest, OrderResponse, OrderItemResponse
from app.schemas.event_schemas import DomainEvent, EventType
from app.events.publisher import EventPublisher
from app.utils.id_generator import generate_order_id

logger = logging.getLogger(__name__)


class OrderService:
    def __init__(
        self,
        order_repo: OrderRepository,
        menu_repo: MenuRepository,
        kitchen_repo: KitchenRepository,
        event_publisher: EventPublisher,
    ):
        self._order_repo = order_repo
        self._menu_repo = menu_repo
        self._kitchen_repo = kitchen_repo
        self._events = event_publisher

    async def create_order(self, request: CreateOrderRequest) -> OrderResponse:
        """Create a new order, validate items against menu, publish event."""
        # Validate menu items and build order items
        order_items: list[OrderItem] = []
        for req_item in request.items:
            menu_item_data = await self._menu_repo.get_item_by_key(
                request.restaurant_id, req_item.menu_item_id
            )
            if not menu_item_data:
                raise ValueError(f"Menu item not found: {req_item.menu_item_id}")
            if not menu_item_data.get("available", True):
                raise ValueError(f"Menu item unavailable: {menu_item_data['name']}")

            modifiers = [
                OrderItemModifier(name=m.name, price_adjustment=m.price_adjustment)
                for m in req_item.modifiers
            ]
            order_items.append(OrderItem(
                menu_item_id=req_item.menu_item_id,
                name=menu_item_data["name"],
                quantity=req_item.quantity,
                unit_price=float(menu_item_data["price"]),
                modifiers=modifiers,
                special_instructions=req_item.special_instructions,
            ))

        # Create order
        order = Order(
            order_id=generate_order_id(),
            restaurant_id=request.restaurant_id,
            table_id=request.table_id,
            items=order_items,
            order_type=request.order_type,
            customer_name=request.customer_name,
            session_id=request.session_id,
            notes=request.notes,
            is_vip=request.is_vip,
        )
        await self._order_repo.create(order)

        # Add items to kitchen queue
        for idx, item in enumerate(order.items):
            queue_item = KitchenQueueItem(
                restaurant_id=order.restaurant_id,
                order_id=order.order_id,
                order_item_index=idx,
                item_name=item.name,
                quantity=item.quantity,
                priority=order.priority,
                special_instructions=item.special_instructions,
            )
            await self._kitchen_repo.add_to_queue(queue_item)

        # Publish event
        await self._events.publish(DomainEvent(
            event_type=EventType.ORDER_CREATED,
            restaurant_id=order.restaurant_id,
            payload={
                "order_id": order.order_id,
                "table_id": order.table_id,
                "total_amount": order.total_amount,
                "item_count": len(order.items),
            },
        ))

        logger.info(f"Order created: {order.order_id} | table={order.table_id}")
        return self._to_response(order)

    async def get_order(self, order_id: str) -> OrderResponse | None:
        order = await self._order_repo.get_by_id(order_id)
        return self._to_response(order) if order else None

    async def update_status(self, order_id: str, status: OrderStatus) -> OrderResponse | None:
        order = await self._order_repo.get_by_id(order_id)
        if not order:
            return None

        await self._order_repo.update_status(order_id, status)
        order.status = status

        # Map status to event type
        event_map = {
            OrderStatus.CONFIRMED: EventType.ORDER_CONFIRMED,
            OrderStatus.PREPARING: EventType.ORDER_PREPARING,
            OrderStatus.READY: EventType.ORDER_READY,
            OrderStatus.SERVED: EventType.ORDER_SERVED,
            OrderStatus.CANCELLED: EventType.ORDER_CANCELLED,
        }
        if status in event_map:
            await self._events.publish(DomainEvent(
                event_type=event_map[status],
                restaurant_id=order.restaurant_id,
                payload={"order_id": order_id, "status": status.value},
            ))

        return self._to_response(order)

    async def get_orders_by_table(self, table_id: str) -> list[OrderResponse]:
        orders = await self._order_repo.get_by_table(table_id)
        return [self._to_response(o) for o in orders]

    async def get_orders_by_status(self, status: OrderStatus) -> list[OrderResponse]:
        orders = await self._order_repo.get_by_status(status)
        return [self._to_response(o) for o in orders]

    def _to_response(self, order: Order) -> OrderResponse:
        return OrderResponse(
            order_id=order.order_id,
            restaurant_id=order.restaurant_id,
            table_id=order.table_id,
            items=[
                OrderItemResponse(
                    menu_item_id=item.menu_item_id,
                    name=item.name,
                    quantity=item.quantity,
                    unit_price=item.unit_price,
                    special_instructions=item.special_instructions,
                    total_price=item.total_price,
                )
                for item in order.items
            ],
            status=order.status,
            order_type=order.order_type,
            customer_name=order.customer_name,
            session_id=order.session_id,
            notes=order.notes,
            total_amount=order.total_amount,
            priority=order.priority,
            is_vip=order.is_vip,
            created_at=order.created_at,
            updated_at=order.updated_at,
        )
