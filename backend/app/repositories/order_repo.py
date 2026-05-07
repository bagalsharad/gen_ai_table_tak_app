from __future__ import annotations
"""Order repository — DynamoDB persistence for orders."""

from decimal import Decimal
from app.models.order import Order, OrderItem, OrderItemModifier, OrderStatus
from app.repositories.base import DynamoDBRepository
from app.utils.id_generator import utc_now


class OrderRepository:
    """Order repository that delegates storage to a backend (DynamoDB or InMemory)."""

    def __init__(self, storage=None):
        self._store = storage if storage is not None else DynamoDBRepository("orders")

    def _to_dynamo(self, order: Order) -> dict:
        return {
            "PK": f"ORDER#{order.order_id}",
            "SK": "META",
            "GSI1PK": f"TABLE#{order.table_id}",
            "GSI1SK": order.created_at,
            "GSI2PK": f"STATUS#{order.status.value}",
            "GSI2SK": order.created_at,
            "GSI3PK": f"REST#{order.restaurant_id}",
            "GSI3SK": order.created_at,
            "order_id": order.order_id,
            "restaurant_id": order.restaurant_id,
            "table_id": order.table_id,
            "status": order.status.value,
            "order_type": order.order_type.value,
            "customer_name": order.customer_name,
            "session_id": order.session_id,
            "notes": order.notes,
            "total_amount": Decimal(str(order.total_amount)),
            "priority": order.priority,
            "is_vip": order.is_vip,
            "created_at": order.created_at,
            "updated_at": order.updated_at,
            "items": [
                {
                    "menu_item_id": item.menu_item_id,
                    "name": item.name,
                    "quantity": item.quantity,
                    "unit_price": Decimal(str(item.unit_price)),
                    "special_instructions": item.special_instructions,
                    "modifiers": [
                        {"name": m.name, "price_adjustment": Decimal(str(m.price_adjustment))}
                        for m in item.modifiers
                    ],
                }
                for item in order.items
            ],
        }

    def _from_dynamo(self, data: dict) -> Order:
        items = []
        for item_data in data.get("items", []):
            modifiers = [
                OrderItemModifier(
                    name=m["name"],
                    price_adjustment=float(m.get("price_adjustment", 0)),
                )
                for m in item_data.get("modifiers", [])
            ]
            items.append(OrderItem(
                menu_item_id=item_data["menu_item_id"],
                name=item_data["name"],
                quantity=int(item_data["quantity"]),
                unit_price=float(item_data["unit_price"]),
                modifiers=modifiers,
                special_instructions=item_data.get("special_instructions", ""),
            ))
        return Order(
            order_id=data["order_id"],
            restaurant_id=data["restaurant_id"],
            table_id=data["table_id"],
            items=items,
            status=OrderStatus(data["status"]),
            order_type=data.get("order_type", "DINE_IN"),
            customer_name=data.get("customer_name", ""),
            session_id=data.get("session_id", ""),
            notes=data.get("notes", ""),
            priority=int(data.get("priority", 0)),
            is_vip=data.get("is_vip", False),
            created_at=data["created_at"],
            updated_at=data.get("updated_at", ""),
        )

    async def create(self, order: Order) -> Order:
        await self._store.put_item(self._to_dynamo(order))
        return order

    async def get_by_id(self, order_id: str) -> Order | None:
        data = await self._store.get_item({"PK": f"ORDER#{order_id}", "SK": "META"})
        return self._from_dynamo(data) if data else None

    async def update_status(self, order_id: str, status: OrderStatus) -> dict:
        return await self._store.update_item(
            key={"PK": f"ORDER#{order_id}", "SK": "META"},
            update_expression="SET #s = :s, updated_at = :u, GSI2PK = :gsi2pk",
            expression_values={
                ":s": status.value,
                ":u": utc_now(),
                ":gsi2pk": f"STATUS#{status.value}",
            },
            expression_names={"#s": "status"},
        )

    async def get_by_table(self, table_id: str, limit: int = 20) -> list[Order]:
        items = await self._store.query(
            key_condition="GSI1PK = :pk",
            expression_values={":pk": f"TABLE#{table_id}"},
            index_name="GSI1",
            limit=limit,
            scan_forward=False,
        )
        return [self._from_dynamo(item) for item in items]

    async def get_by_status(self, status: OrderStatus, limit: int = 50) -> list[Order]:
        items = await self._store.query(
            key_condition="GSI2PK = :pk",
            expression_values={":pk": f"STATUS#{status.value}"},
            index_name="GSI2",
            limit=limit,
            scan_forward=False,
        )
        return [self._from_dynamo(item) for item in items]

    async def get_by_restaurant(self, restaurant_id: str, limit: int = 50) -> list[Order]:
        items = await self._store.query(
            key_condition="GSI3PK = :pk",
            expression_values={":pk": f"REST#{restaurant_id}"},
            index_name="GSI3",
            limit=limit,
            scan_forward=False,
        )
        return [self._from_dynamo(item) for item in items]
